"""Extract every shipped localization resource, export all English targets.

Raw resources for other cultures are retained for reference. Working tables are
seeded only if absent. No translation, injection, fonts or patch creation.
"""
import collections
import csv
import importlib.util
import io
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def write_csv(path, fields, rows):
    csv.field_size_limit(64 * 1024 * 1024)
    path.parent.mkdir(parents=True, exist_ok=True)
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(fields)
    writer.writerows(rows)
    content = buffer.getvalue().encode("utf-8-sig")
    path.write_bytes(content)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        actual = list(csv.reader(stream))
    if actual != [list(fields)] + [list(r) for r in rows]:
        raise ValueError(f"CSV verification failed: {path}")
    return content


def main():
    project = json.loads((ROOT / "project.json").read_text(encoding="utf-8"))
    version = project["game"]["version"]
    pak = ROOT / "01_original" / version / "Cronos/Content/Paks/Cronos-Windows.pak"
    extracted = ROOT / "02_extracted" / version
    repak = ROOT / "tools/bin/repak/repak.exe"
    index = subprocess.run([str(repak), "list", str(pak)], check=True,
                           capture_output=True, encoding="utf-8").stdout.splitlines()
    selected = sorted(p for p in index if p.endswith((".locres", ".locmeta")))
    cmd = [str(repak), "unpack", str(pak), "-o", str(extracted), "--force"]
    for path in selected:
        cmd.extend(["-i", path])
    subprocess.run(cmd, check=True, cwd=ROOT)
    spec = importlib.util.spec_from_file_location("skill_locres", ROOT / "tools/vendor/game-arabization/locres_tool.py")
    parser = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parser)
    parser.MAGIC = bytes.fromhex("0e147475674a03fc4a15909dc3377f1b")
    pools = []
    english = []
    game = []
    targets = []
    for path in selected:
        if not path.endswith(".locres"):
            continue
        raw = (extracted / path).read_bytes()
        resource = parser.Locres(raw)
        if resource.build() != raw:
            raise ValueError(f"Roundtrip differs: {path}")
        if resource.array_end != len(raw):
            raise ValueError(f"Unconsumed file bytes: {path}")
        pools.append({"file": path, "rows": len(resource.entries), "roundtrip": True})
        if Path(path).parent.name != "en":
            continue
        name = Path(path).stem
        table = "dialogue" if name == "Dialog" else name.lower()
        rows = [(e["ns"], e["key"], resource.text_of(e), "") for e in resource.entries]
        incoming = ROOT / "03_translation/incoming" / version / (table + ".csv")
        content = write_csv(incoming, ["namespace", "key", "source", "target"], rows)
        working = ROOT / "03_translation/tables" / (table + ".csv")
        if not working.exists():
            working.write_bytes(content)
        readable = "\n\n".join(f"[{ns}/{key}]\n{text}" for ns, key, text, _ in rows)
        destination = extracted / "text_exports" / (table + ".txt")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(readable + "\n", encoding="utf-8-sig")
        combined = [(path, *row) for row in rows]
        english.extend(combined)
        if path.startswith("Cronos/Content/Localization/"):
            game.extend(combined)
        targets.append({"target": name, "file": path, "table": working.relative_to(ROOT).as_posix(),
                        "rows": len(rows), "unique_texts": len({r[2] for r in rows}),
                        "roundtrip_byte_identical": True})
    fields = ["resource", "namespace", "key", "source", "target"]
    exports = extracted / "text_exports"
    write_csv(exports / "all_game_texts.csv", fields, game)
    write_csv(exports / "all_english_texts.csv", fields, english)
    long_texts = [row for row in game if row[0].endswith("/Game.locres") and len(row[3]) >= 300]
    write_csv(exports / "long_game_texts.csv", fields, long_texts)
    (exports / "long_game_texts.txt").write_text(
        "\n\n".join(f"[{ns}/{key}]\n{source}" for _, ns, key, source, _ in long_texts) + "\n", encoding="utf-8-sig")
    for filename, rows in [("all_game_texts.txt", game), ("all_english_texts.txt", english)]:
        text = "\n\n".join(f"[{resource} | {ns}/{key}]\n{source}" for resource, ns, key, source, _ in rows)
        (exports / filename).write_text(text + "\n", encoding="utf-8-sig")
    report = {
        "scope": "All locres/locmeta files in PAK; all English localization targets exported",
        "english_game_rows": len(game),
        "english_game_unique_texts": len({r[3] for r in game}),
        "additional_game_rows_over_previous_dialogue": len(game) - 2626,
        "long_game_texts_at_least_300_characters": len(long_texts),
        "all_english_rows_including_engine_and_plugins": len(english),
        "raw_localization_files": len(selected),
        "raw_locres_files_roundtrip_verified": len(pools),
        "english_targets": targets,
        "all_cultures": pools,
        "notes": ["No targets filled; working tables are preserved if already present",
                  "Combined files are generated views; edit separate working tables only",
                  "Asset investigation is reported separately; complete localization coverage is not proof every image or asset text is localized"]
    }
    (ROOT / "08_qa/audit/all_texts_extraction.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "all_cultures"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
