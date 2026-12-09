"""Player text catalog from locres, typed FText and UStringTable payloads.

No minimum text length or word-count filter. No generic FString/name dump is
promoted to player text. Sources for the serialized layouts:
https://github.com/FabianFG/CUE4Parse/blob/master/CUE4Parse/UE4/Objects/Core/i18N/FText.cs
https://github.com/FabianFG/CUE4Parse/blob/master/CUE4Parse/UE4/Assets/Exports/Internationalization/FStringTable.cs

This is a structural scanner, not a complete Blueprint execution interpreter.
Stored defaults/unused alternatives can remain; runtime visibility is not proved.
"""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import struct
import unicodedata
import zlib

from extract_all_texts import ROOT, write_csv

TAG = bytes.fromhex("c1832a9e")
I32 = struct.Struct("<i")
U32 = struct.Struct("<I")
TEXT = re.compile(rb"(?=[\x00-\x1f]\x00\x00\x00(?:\x00(?!\x00{12})|\x0b|\xff))")
INDEX = re.compile(r"^\S+\s+\w+\s+ExportBundleData\s+(\d+)\s+(.+)$")
TECH_PATHS = ("/art/", "/vfx/", "/animations/", "/textures/", "/materials/",
              "/meshes/", "/wwiseaudio/", "/metahumans/", "/shared/")
DEV_PATHS = ("/debug/", "/developers/", "/editor/", "/test/", "/testdialogs/", "/gym/",
             "/leveldesign/", "/placeholders/", "/blockout/")
EDITOR_NS = {"CronosEditorToolbar", "CronosEditorStatics", "ActorReferencesViewer", "AssetTypeActions",
             "BTEnemySpawnerDetails", "CanCreateActor", "DataLayersExportUtility", "EnvQueryGenerator",
             "SavesValidator", "SHProtoEditor"}
PLACEHOLDERS = {"Don't Remove Me!", "Text Block", "TextBlock", "(DEVELOPMENT ONLY)", "DEVELOPMENT ONLY"}
ASCII_RUN = re.compile(rb"[\x09\x0a\x0d\x20-\x7e]+")
WIDE_LENGTH = re.compile(rb"..\xff\xff", re.DOTALL)


def plain_strings(data):
    """Length-checked strings for the explicitly identified credits data asset."""
    for match in ASCII_RUN.finditer(data):
        pos, end = match.start() - 4, match.end()
        if pos >= 0 and end < len(data) and data[end] == 0 and integer(data, pos) == end - match.start() + 1:
            yield pos, match.group().decode("ascii")
    for match in WIDE_LENGTH.finditer(data):
        try:
            if -2_000_000 <= integer(data, match.start()) <= -2:
                source, _ = fstring(data, match.start())
                if source:
                    yield match.start(), source
        except Invalid:
            continue


class Invalid(ValueError):
    pass


def integer(data, pos):
    if pos < 0 or pos + 4 > len(data):
        raise Invalid("integer outside payload")
    return I32.unpack_from(data, pos)[0]


def fstring(data, pos, maximum=2_000_000):
    count = integer(data, pos)
    pos += 4
    if count == 0:
        return "", pos
    if abs(count) > maximum:
        raise Invalid("FString length out of range")
    size = count if count > 0 else -count * 2
    end = pos + size
    if end > len(data):
        raise Invalid("FString outside payload")
    raw = data[pos:end]
    if count > 0:
        if raw[-1:] != b"\0":
            raise Invalid("ANSI terminator missing")
        value = raw[:-1].decode("latin-1")
    else:
        if raw[-2:] != b"\0\0":
            raise Invalid("UTF16 terminator missing")
        try:
            value = raw[:-2].decode("utf-16-le")
        except UnicodeDecodeError as exc:
            raise Invalid("invalid UTF16") from exc
    if "\0" in value or any(unicodedata.category(c) == "Cc" and c not in "\r\n\t" for c in value):
        raise Invalid("control character inside text")
    return value, end


def name_map(header):
    data = header.read_bytes()
    if data[:4] != TAG or integer(data, 4) != -8:
        raise Invalid("unexpected legacy package header")
    custom = integer(data, 24)
    if not 0 <= custom <= 1000:
        raise Invalid("custom version count")
    folder, cursor = fstring(data, 32 + 20 * custom, 4096)
    count, offset = struct.unpack_from("<II", data, cursor + 4)
    if count > 1_000_000 or offset >= len(data):
        raise Invalid("name map bounds")
    names = []
    for _ in range(count):
        value, offset = fstring(data, offset, 65536)
        names.append(value)
        offset += 4  # serialized name hashes
    return folder, names


def string_table(data):
    # Cooked UStringTable has no authored UObject properties in these packages.
    if data[:6] != b"\0\1\0\0\0\0":
        return None
    try:
        namespace, cursor = fstring(data, 6, 512)
        if namespace and not re.fullmatch(r"[\w. /:-]+", namespace):
            return None
        count = integer(data, cursor)
        cursor += 4
        if not 1 <= count <= 100000:
            return None
        entries = []
        keys = set()
        for _ in range(count):
            offset = cursor
            key, cursor = fstring(data, cursor, 2048)
            value, cursor = fstring(data, cursor)
            if not key or key in keys:
                return None
            keys.add(key)
            entries.append((key, value, offset))
        metadata = integer(data, cursor)
        cursor += 4
        if not 0 <= metadata <= count:
            return None
        for _ in range(metadata):
            _, cursor = fstring(data, cursor, 2048)
            fields = integer(data, cursor)
            cursor += 4
            if not 0 <= fields <= 1000:
                return None
            for _ in range(fields):
                cursor += 8  # FName metadata key
                _, cursor = fstring(data, cursor)
        if data[cursor:] != TAG:
            return None
        return namespace, entries
    except (Invalid, struct.error):
        return None


def scan_asset(item):
    root, relative = item
    path = Path(root) / relative
    if not path.exists() and path.suffix == ".uasset":
        path = path.with_suffix(".umap")
    export = path.with_suffix(".uexp")
    data = export.read_bytes()
    table = string_table(data)
    names = None
    package = ""
    if table:
        # Names are only read when needed to validate/resolve a table reference.
        try:
            package, names = name_map(path)
        except (Invalid, struct.error, OSError):
            names = []
        if table and "StringTable" not in names:
            table = None
    records = []
    unresolved = []
    for match in TEXT.finditer(data):
        start = match.start()
        history = data[start + 4]
        cursor = start + 5
        try:
            if history == 0:
                ns, cursor = fstring(data, cursor, 512)
                key, cursor = fstring(data, cursor, 512)
                source, cursor = fstring(data, cursor)
                if not key or not key.isascii():
                    continue
                if ns and any(c in ns for c in "\r\n\t"):
                    continue
                if key and any(c in key for c in "\r\n\t"):
                    continue
                records.append((start, "FText.Base", ns, key, source, ""))
            elif history == 255:
                if integer(data, cursor) != 1:
                    continue
                source, cursor = fstring(data, cursor + 4)
                if source:
                    records.append((start, "FText.Invariant", "", "", source, ""))
            else:
                if names is None:
                    package, names = name_map(path)
                index, number = struct.unpack_from("<ii", data, cursor)
                if number != 0 or not 0 <= index < len(names):
                    continue
                key, cursor = fstring(data, cursor + 8, 2048)
                table_id = names[index]
                if key and key.isascii() and (table_id.startswith("/") or re.fullmatch(r"[\w.]+", table_id)):
                    unresolved.append((start, table_id, key))
        except (Invalid, struct.error, OSError):
            continue
    ids = sorted(set(m.group(1).decode("ascii") for m in re.finditer(rb"DFr_([A-Fa-f0-9]{1,8})(?![A-Fa-f0-9])", data)))
    if relative.endswith("/CreditsConfig_DA_Game.uasset"):
        records.extend((offset, "Credits.FString", "", "", value, "") for offset, value in plain_strings(data))
    return relative, len(data), records, unresolved, (package, table) if table else None, ids


def dev_asset(asset):
    if "/Content/Game/Dialogs/" in asset:
        return False  # Keep every packaged dialogue, including unused/test alternatives.
    return (any(value in asset.lower() for value in DEV_PATHS) or
            bool(re.search(r"(?:Test|Debug)(?:[/_.]|$)|TestLevel|Testing", asset)) or
            Path(asset).stem.endswith("_Enum"))


def category(ns, key, asset=""):
    lower = (ns + " " + key + " " + asset).lower()
    if ns == "Dialog" or "/content/game/dialogs/" in lower:
        return "dialogue"
    if "/credits/" in lower or "creditsconfig" in lower:
        return "credits"
    if "settings" in lower or "ui.game.option" in lower or ns == "MappingsName_ST":
        return "settings_and_controls"
    if (ns in ("Menu_ST", "StartMenus_ST", "UI") or "ui.menu" in lower or
            "ui.main.menu" in lower or "/mainmenu/" in lower or "/ui/menu/" in lower):
        return "main_menu"
    if "/notes/" in lower or "travelog" in lower or "note" in key.lower():
        return "notes_and_documents"
    return "gameplay_and_interface"


def source_crc(text):
    wide = text.encode("utf-16-le")
    return zlib.crc32(b"".join(wide[i:i + 2] + b"\0\0" for i in range(0, len(wide), 2)))


def main():
    project = json.loads((ROOT / "project.json").read_text(encoding="utf-8"))
    version = project["game"]["version"]
    base = ROOT / "02_extracted" / version
    assets = base / "legacy_assets"
    out = base / "player_texts"
    out.mkdir(parents=True, exist_ok=True)
    localized = {}
    all_localized = {}
    canonical = []
    excluded = []
    for target in ("dialogue", "game", "engine", "xess", "onlinesubsystem", "onlinesubsystemsteam", "onlinesubsystemutils"):
        with (ROOT / "03_translation/incoming" / version / (target + ".csv")).open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                identity = row["namespace"], row["key"]
                all_localized.setdefault(identity, row["source"])
                if target not in ("dialogue", "game"):
                    continue
                localized[identity] = row["source"]
                if row["namespace"] in EDITOR_NS:
                    excluded.append((target, row["namespace"], row["key"], row["source"], "editor namespace"))
                    continue
                canonical.append({"id": f"{target}|{row['namespace']}|{row['key']}",
                                  "namespace": row["namespace"], "key": row["key"], "source": row["source"],
                                  "category": category(*identity), "origin": "English locres", "asset": "", "offset": ""})
    spec = importlib.util.spec_from_file_location("skill_locres", ROOT / "tools/vendor/game-arabization/locres_tool.py")
    parser = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parser)
    parser.MAGIC = bytes.fromhex("0e147475674a03fc4a15909dc3377f1b")
    hashes = {}
    for table in project["tables"]:
        source_path = table.get("from", "").replace("{ver}", version)
        if source_path.endswith(".locres"):
            resource = parser.Locres((ROOT / source_path).read_bytes())
            for entry in resource.entries:
                hashes.setdefault((entry["ns"], entry["key"]), entry["src"])
    selected = []
    for line in (ROOT / "08_qa/audit/iostore_file_index.txt").read_text(encoding="utf-8-sig").splitlines():
        match = INDEX.match(line)
        if not match:
            continue
        size, relative = int(match[1]), match[2][9:]
        if not relative.startswith("Cronos/") or any(x in relative.lower() for x in TECH_PATHS):
            continue
        # Large graphics buffers do not contain user-authored FText properties;
        # UI texture resources were retained in the raw extraction, not decoded here.
        if size > 16 * 1024 * 1024:
            continue
        selected.append((str(assets), relative))
    cache = out / "typed_scan_cache.json"
    if cache.exists():
        cached = json.loads(cache.read_text(encoding="utf-8"))
    else:
        cached = {}
    if cached.get("version") == 2 and cached.get("assets") == [item[1] for item in selected]:
        results = cached["results"]
        changed = False
        for index, result in enumerate(results):
            stem = Path(result[0]).stem
            if not result[4] and (stem.startswith("ST_") or re.search(r"_ST(?:_|$)", stem)):
                refreshed = scan_asset((str(assets), result[0]))
                if refreshed[4]:
                    results[index] = refreshed
                    changed = True
        if changed:
            cached["results"] = results
            cache.write_text(json.dumps(cached, ensure_ascii=False), encoding="utf-8")
        print(f"Reused {len(results)} typed scan results", flush=True)
    else:
        results = []
        with ProcessPoolExecutor(max_workers=4) as workers:
            for count, result in enumerate(workers.map(scan_asset, selected, chunksize=16), 1):
                results.append(result)
                if count % 5000 == 0:
                    print(f"Typed text scan: {count}/{len(selected)} assets", flush=True)
        cache.write_text(json.dumps({"version": 2, "assets": [i[1] for i in selected], "results": results}, ensure_ascii=False), encoding="utf-8")
    tables = {}
    table_list = []
    for asset, _, records, refs, info, ids in results:
        if not info:
            continue
        package, (namespace, entries) = info
        table = {"asset": asset, "namespace": namespace, "entries": {key: value for key, value, _ in entries}}
        for alias in (package, package + "." + Path(asset).stem, namespace):
            tables[alias.lower()] = table
        table_list.append(table)
    references = []
    additions = []
    seen = set()
    rejected = []
    missing_tables = []
    dialogue_assets = defaultdict(set)

    def add(asset, offset, kind, ns, key, stored, table_id=""):
        bad_identity = (kind == "FText.Base" and ns == "" and (ns, key) not in localized and
                        not re.fullmatch(r"[A-Fa-f0-9]{32}|Text_[A-Fa-f0-9]+", key))
        internal_path = bool(re.match(r"/(?:Game|Engine|Script|ACLPlugin|GameBase)/", stored))
        if dev_asset(asset) or ns in EDITOR_NS or stored in PLACEHOLDERS or bad_identity or internal_path:
            rejected.append((asset, str(offset), kind, ns, key, stored))
            return
        identity_key = (ns, key)
        may_localize = key and (stored == "" or hashes.get(identity_key) == source_crc(stored))
        source = all_localized.get(identity_key, stored) if may_localize else stored
        if source == "":
            return
        references.append((asset, str(offset), kind, ns, key, source, stored, table_id))
        if (ns, key) in localized and source == localized[(ns, key)]:
            return
        identity = (ns, key, source) if key else (asset, offset, source)
        if identity in seen:
            return
        seen.add(identity)
        additions.append({"id": "asset|" + hashlib.sha256(repr(identity).encode("utf-8")).hexdigest(),
                          "namespace": ns, "key": key, "source": source,
                          "category": category(ns, key, asset), "origin": kind,
                          "asset": asset, "offset": str(offset)})

    for asset, size, records, refs, info, ids in results:
        for line_id in ids:
            dialogue_assets["Text_" + line_id.upper()].add(asset)
        for offset, kind, ns, key, source, table_id in records:
            add(asset, offset, kind, ns, key, source, table_id)
        for offset, table_id, key in refs:
            if not key.isascii():
                continue
            table = tables.get(table_id.lower())
            if table and key in table["entries"]:
                add(asset, offset, "FText.StringTableEntry", table["namespace"], key, table["entries"][key], table_id)
            elif (table_id, key) in all_localized:
                add(asset, offset, "FText.StringTableEntry", table_id, key, all_localized[(table_id, key)], table_id)
            else:
                missing_tables.append((asset, str(offset), table_id, key))
        if info:
            package, (ns, entries) = info
            for key, source, offset in entries:
                add(asset, offset, "UStringTable", ns, key, source, package)
    with (ROOT / "03_translation/tables/dialogue_extra.csv").open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if dev_asset(row["asset"]):
                continue
            identity = ("template", row["source"])
            if identity in seen:
                continue
            seen.add(identity)
            additions.append({"id": "dialogue_template|" + row["id"], "namespace": "", "key": "", "source": row["source"],
                              "category": "dialogue", "origin": "Stored dialogue template",
                              "asset": row["asset"], "offset": row["offset"]})
    by_identity = defaultdict(list)
    for asset, offset, kind, ns, key, source, stored, table_id in references:
        by_identity[(ns, key)].append(asset)
    for row in canonical:
        linked = sorted(set(by_identity[(row["namespace"], row["key"])]))
        if row["namespace"] == "Dialog":
            linked = sorted(set(linked) | dialogue_assets[row["key"]])
        row["asset"] = " | ".join(linked)
        if row["category"] == "gameplay_and_interface" and linked:
            row["category"] = category(row["namespace"], row["key"], linked[0])
    combined = canonical + additions
    fields = ["id", "category", "namespace", "key", "source", "target", "origin", "asset", "offset"]

    def export(name, rows):
        data = [tuple(row.get(field, "") if field != "target" else "" for field in fields) for row in rows]
        content = write_csv(out / (name + ".csv"), fields, data)
        (out / (name + ".txt")).write_text(
            "\n\n".join(f"[{row['id']}]\n{row['source']}" for row in rows) + "\n", encoding="utf-8-sig")
        return content

    export("all_player_texts", combined)
    export("all_dialogue", [r for r in combined if r["category"] == "dialogue"])
    menu = [r for r in combined if r["category"] in ("main_menu", "settings_and_controls")]
    export("main_menu_and_settings", menu)
    export("single_characters_and_short_labels", [r for r in combined if len(r["source"]) <= 4])
    export("credits", [r for r in combined if r["category"] == "credits"])
    additional = export("additional_typed_asset_texts", additions)
    incoming = ROOT / "03_translation/incoming" / version / "player_asset_texts.csv"
    incoming.write_bytes(additional)
    working = ROOT / "03_translation/tables/player_asset_texts.csv"
    if not working.exists():
        working.write_bytes(additional)
    write_csv(out / "typed_text_references.csv", ["asset", "offset", "type", "namespace", "key", "effective_english", "stored_source", "table_id"], references)
    write_csv(ROOT / "08_qa/audit/player_text_excluded.csv", ["asset", "offset", "type", "namespace", "key", "source"], rejected)
    write_csv(ROOT / "08_qa/audit/unresolved_string_tables.csv", ["asset", "offset", "table_id", "key"], missing_tables)
    chars = Counter(c for row in combined for c in row["source"])
    write_csv(out / "character_inventory.csv", ["character", "codepoint", "unicode_name", "occurrences"],
              [(c, f"U+{ord(c):04X}", unicodedata.name(c, "CONTROL"), str(n)) for c, n in sorted(chars.items())])
    report = {"assets_scanned_for_typed_text": len(results), "export_bytes_scanned": sum(r[1] for r in results),
              "string_table_assets": [{"asset": t["asset"], "namespace": t["namespace"], "entries": len(t["entries"])} for t in table_list],
              "typed_text_references": len(references), "additional_asset_rows": len(additions),
              "player_text_rows": len(combined), "main_menu_and_settings_rows": len(menu),
              "dialogue_rows": sum(r["category"] == "dialogue" for r in combined),
              "single_character_rows": sum(len(r["source"]) == 1 for r in combined),
              "short_labels_up_to_four_characters": sum(len(r["source"]) <= 4 for r in combined),
              "unique_characters": len(chars), "excluded_developer_asset_texts": len(rejected),
              "excluded_editor_localization_rows": len(excluded), "unresolved_table_references": len(missing_tables),
              "categories": dict(Counter(r["category"] for r in combined)),
              "limitations": ["Asset defaults and unused alternatives are stored text, not proof of runtime visibility",
                              "This catalogs serialized Base/Invariant/StringTable FText and locres; it does not execute Blueprints",
                              "No OCR/transcription. Graphics, animation, audio buffers and large graphics packages excluded from typed scan; raw extraction remains available."]}
    (ROOT / "08_qa/audit/player_text_extraction.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
