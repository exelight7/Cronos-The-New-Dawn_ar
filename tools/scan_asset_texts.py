"""Catalog length-checked FString text in extracted legacy exports.

Dialogue text is also stored in ElevenLabs template parameter strings. Those
records are kept separately from general text candidates, which may include
development messages and are not asserted to be visible during gameplay.
"""
import collections
from concurrent.futures import ProcessPoolExecutor
import csv
import json
from pathlib import Path
import re
import struct
import unicodedata

from extract_all_texts import ROOT, write_csv

# Only start at a run boundary. Without this anchor, a long printable binary
# run without a trailing NUL causes quadratic retries at every byte position.
ASCII = re.compile(rb"(?<![\x09\x0a\x0d\x20-\x7e])[\x09\x0a\x0d\x20-\x7e]{5,}\x00")
WIDE_LENGTH = re.compile(rb"..\xff\xff", re.DOTALL)
WORDS = re.compile(r"[^\W\d_]+", re.UNICODE)


def fstrings(data):
    seen = set()
    for match in ASCII.finditer(data):
        pos = match.start() - 4
        if pos >= 0 and struct.unpack_from("<i", data, pos)[0] == len(match.group()):
            seen.add(pos)
            yield pos, match.group()[:-1].decode("ascii"), "ansi"
    for match in WIDE_LENGTH.finditer(data):
        pos = match.start()
        count = -struct.unpack_from("<i", data, pos)[0]
        if not 6 <= count <= 100000:
            continue
        end = pos + 4 + count * 2
        if end > len(data) or data[end - 2:end] != b"\0\0":
            continue
        try:
            value = data[pos + 4:end - 2].decode("utf-16-le")
        except UnicodeDecodeError:
            continue
        if "\0" in value or any(unicodedata.category(c) == "Cc" and c not in "\r\n\t" for c in value):
            continue
        if pos not in seen:
            yield pos, value, "utf16"


def normalize(text):
    return " ".join(text.split())


def read_strings(path):
    data = path.read_bytes()
    return path, len(data), list(fstrings(data))


def main():
    project = json.loads((ROOT / "project.json").read_text(encoding="utf-8"))
    version = project["game"]["version"]
    extracted = ROOT / "02_extracted" / version
    assets = extracted / "legacy_assets"
    known = set()
    for name in ("dialogue", "game"):
        path = ROOT / "03_translation/incoming" / version / (name + ".csv")
        with path.open(encoding="utf-8-sig", newline="") as stream:
            known.update(row["source"] for row in csv.DictReader(stream))
    normalized = {normalize(text) for text in known}
    dialogue = []
    candidates = []
    extra = []
    count = byte_count = 0
    workers = ProcessPoolExecutor(max_workers=4)
    for path, size, strings in workers.map(read_strings, sorted(assets.rglob("*.uexp")), chunksize=32):
        count += 1
        byte_count += size
        rel = path.relative_to(assets).as_posix()
        for offset, value, encoding in strings:
            if value.startswith("mdl=") and ";txt=" in value and value.endswith(";"):
                text = value.split(";txt=", 1)[1][:-1]
                coverage = "exact" if text in known else "whitespace_only" if normalize(text) in normalized else "absent"
                row = (f"{rel}|{offset}|tts", text, "", rel, str(offset), encoding, coverage)
                dialogue.append(row)
                if coverage == "absent":
                    extra.append(row)
                continue
            words = WORDS.findall(value)
            if len(words) < 2 or sum(map(len, words)) < 8 or not any(len(w) >= 3 for w in words):
                continue
            if value.startswith(("/Game/", "/Engine/", "/Script/", "../../../", "Texture2D ")):
                continue
            coverage = "exact" if value in known else "whitespace_only" if normalize(value) in normalized else "absent"
            candidates.append((f"{rel}|{offset}|fstring", value, "", rel, str(offset), encoding, coverage))
        if count % 5000 == 0:
            print(f"Scanned {count} packages, {len(dialogue)} dialogue templates, {len(candidates)} FString candidates", flush=True)
    workers.shutdown()
    fields = ["id", "source", "target", "asset", "offset", "encoding", "localization_match"]
    out = extracted / "text_exports"
    write_csv(out / "dialogue_asset_lines.csv", fields, dialogue)
    content = write_csv(ROOT / "03_translation/incoming" / version / "dialogue_extra.csv", fields, extra)
    working = ROOT / "03_translation/tables/dialogue_extra.csv"
    if not working.exists():
        working.write_bytes(content)
    write_csv(out / "asset_text_candidates.csv", fields, candidates)
    write_csv(out / "asset_text_candidates_not_in_locres.csv", fields, [r for r in candidates if r[-1] == "absent"])
    complete = []
    for name in ("dialogue", "game"):
        with (ROOT / "03_translation/incoming" / version / (name + ".csv")).open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                complete.append((f"{name}|{row['namespace']}|{row['key']}", row["source"], "", name,
                                 row["namespace"], row["key"], "", "", "localized"))
    complete.extend((row[0], row[1], "", "dialogue_asset_template", "", "", row[3], row[4],
                     "stored template; may be draft/unused") for row in extra)
    write_csv(out / "complete_game_texts.csv",
              ["id", "source", "target", "origin", "namespace", "key", "asset", "offset", "context"], complete)
    (out / "complete_game_texts.txt").write_text(
        "\n\n".join(f"[{row[0]} | {row[-1]}]\n{row[1]}" for row in complete) + "\n", encoding="utf-8-sig")
    for name, rows in [("dialogue_asset_lines", dialogue), ("dialogue_extra", extra),
                       ("asset_text_candidates_not_in_locres", [r for r in candidates if r[-1] == "absent"])]:
        text = "\n\n".join(f"[{r[3]} @ {r[4]} | {r[-1]}]\n{r[1]}" for r in rows)
        (out / (name + ".txt")).write_text(text + "\n", encoding="utf-8-sig")
    report = {
        "scan_method": "FString length and terminator validation, ANSI/UTF16; template text read from stored txt parameter",
        "packages_scanned": count,
        "export_bytes_scanned": byte_count,
        "dialogue_template_occurrences": len(dialogue),
        "dialogue_template_coverage": dict(collections.Counter(r[-1] for r in dialogue)),
        "additional_dialogue_occurrences": len(extra),
        "additional_dialogue_unique_texts": len({r[1] for r in extra}),
        "additional_dialogue_assets": len({r[3] for r in extra}),
        "complete_game_text_view_rows": len(complete),
        "general_text_candidate_occurrences": len(candidates),
        "general_candidates_absent_from_locres": sum(r[-1] == "absent" for r in candidates),
        "general_candidates_are_unclassified": True,
        "limitations": ["Stored synthesis templates may be drafts or unused; runtime visibility is unverified",
                        "General FString candidates may include debug messages or technical strings",
                        "No OCR of textures/videos, no speech recognition; no assertion of every visible game string",
                        "FString extraction is a catalog, not property-level asset decoding or an injection tool"],
    }
    (ROOT / "08_qa/audit/asset_text_scan.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
