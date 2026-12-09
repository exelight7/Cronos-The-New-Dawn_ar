"""Reproduce English dialogue extraction only; never translate or build a patch.

The supplied locres_tool.py has an incorrect MAGIC constant. Override it in memory
using the standard signature confirmed by UnrealLocres/LocresLib/LocresFile.cs:
https://github.com/akintos/UnrealLocres/blob/master/LocresLib/LocresFile.cs
The vendored skill remains unchanged.
"""
import collections
import csv
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
MAGIC = bytes.fromhex("0e147475674a03fc4a15909dc3377f1b")


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    project = json.loads((ROOT / "project.json").read_text(encoding="utf-8"))
    version = project["game"]["version"]
    rel = "Cronos/Content/Localization/Dialog/en/Dialog.locres"
    meta = "Cronos/Content/Localization/Dialog/Dialog.locmeta"
    pak = ROOT / "01_original" / version / "Cronos/Content/Paks/Cronos-Windows.pak"
    extracted = ROOT / "02_extracted" / version
    repak = ROOT / "tools/bin/repak/repak.exe"
    subprocess.run([str(repak), "unpack", str(pak), "-o", str(extracted),
                    "--force", "-i", rel, "-i", meta], check=True, cwd=ROOT)

    spec = importlib.util.spec_from_file_location(
        "skill_locres", ROOT / "tools/vendor/game-arabization/locres_tool.py")
    parser = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parser)
    parser.MAGIC = MAGIC
    raw_path = extracted / rel
    raw = raw_path.read_bytes()
    if raw[:16] != MAGIC or raw[16] != 3:
        raise ValueError("Expected standard locres v3")
    locres = parser.Locres(raw)
    if locres.build() != raw:
        raise ValueError("Unchanged locres roundtrip differs")
    if not (locres.body_end == locres.array_offset and locres.array_end == len(raw)):
        raise ValueError("Unconsumed locres bytes")
    if locres.entries_count != len(locres.entries):
        raise ValueError("Entry count mismatch")
    keys = [(e["ns"], e["key"]) for e in locres.entries]
    if len(set(keys)) != len(keys):
        raise ValueError("Duplicate namespace/key pairs")
    counts = collections.Counter(e["idx"] for e in locres.entries)
    for i, item in enumerate(locres.strings):
        if item[2] != counts[i]:
            raise ValueError("String reference count mismatch")
    records = [(e["ns"], e["key"], locres.text_of(e), "") for e in locres.entries]
    buf = io.StringIO(newline="")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["namespace", "key", "source", "target"])
    writer.writerows(records)
    csv_bytes = buf.getvalue().encode("utf-8-sig")
    incoming = ROOT / "03_translation/incoming" / version / "dialogue.csv"
    incoming.parent.mkdir(parents=True, exist_ok=True)
    incoming.write_bytes(csv_bytes)
    table = ROOT / "03_translation/tables/dialogue.csv"
    if not table.exists():
        table.write_bytes(csv_bytes)
    # Confirm CSV quoting preserves every key, whitespace, tag and newline.
    with incoming.open(encoding="utf-8-sig", newline="") as stream:
        loaded = list(csv.DictReader(stream))
    if [tuple(row[c] for c in ("namespace", "key", "source", "target"))
            for row in loaded] != records:
        raise ValueError("CSV does not match locres")
    text = "\n\n".join(f"[{ns}/{key}]\n{source}" for ns, key, source, _ in records)
    (extracted / "dialogue.txt").write_text(text + "\n", encoding="utf-8-sig")
    report = {
        "scope": "English Dialog target only; no translation, UI, fonts, injection or patch",
        "version_label": version,
        "version_note": "Local extraction date label; game build number not established",
        "locres_version": locres.version,
        "rows": len(records),
        "namespaces": sorted({e["ns"] for e in locres.entries}),
        "unique_texts": len({r[2] for r in records}),
        "string_pool_entries": len(locres.strings),
        "translated_rows": sum(bool(r[3]) for r in records),
        "roundtrip_byte_identical": True,
        "csv_matches_every_source_entry": True,
        "string_reference_counts_verified": True,
        "speaker_timing_scene_metadata": "Not present in this locres; not inferred",
        "pak_sha256": sha(pak),
        "locres_sha256": sha(raw_path),
        "csv_sha256": sha(incoming),
        "repak_sha256": sha(repak),
        "parser_sha256": sha(ROOT / "tools/vendor/game-arabization/locres_tool.py"),
        "parser_adapter": "Standard magic override in memory; vendored source untouched",
    }
    audit = ROOT / "08_qa/audit/dialogue_extraction.json"
    audit.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print("Existing working table preserved; incoming export verified.")


if __name__ == "__main__":
    main()
