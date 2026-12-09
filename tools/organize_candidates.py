"""Create a compact review view; preserve all original candidate occurrences."""
import csv
import hashlib
import json
import re

from extract_all_texts import ROOT, write_csv


def main():
    version = json.loads((ROOT / "project.json").read_text(encoding="utf-8"))["game"]["version"]
    out = ROOT / "02_extracted" / version / "text_exports"
    csv.field_size_limit(64 * 1024 * 1024)
    groups = {}
    total = 0
    with (out / "asset_text_candidates_not_in_locres.csv").open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            source = row["source"]
            if source not in groups:
                groups[source] = {"count": 0, "asset": row["asset"], "offset": row["offset"]}
            groups[source]["count"] += 1
            total += 1
    rows = [(hashlib.sha256(source.encode("utf-8")).hexdigest(), source, "", str(info["count"]),
             info["asset"], info["offset"]) for source, info in groups.items()]
    write_csv(out / "asset_text_candidates_unique.csv",
              ["id", "source", "target", "occurrences", "example_asset", "example_offset"], rows)
    english = []
    for row in rows:
        letters = [c for c in row[1] if c.isalpha()]
        words = re.findall(r"[A-Za-z]+", row[1])
        if (len(words) >= 2 and letters and
                sum(c.isascii() for c in letters) / len(letters) >= 0.95 and
                max(map(len, words)) <= 40):
            english.append(row)
    write_csv(out / "english_asset_text_candidates.csv",
              ["id", "source", "target", "occurrences", "example_asset", "example_offset"], english)
    report = {
        "unclassified_occurrences_absent_from_locres": total,
        "unique_unclassified_texts_absent_from_locres": len(rows),
        "english_looking_review_candidates": len(english),
        "note": "Review views only; full catalog retained. May include technical strings or accidental binary matches; not confirmed gameplay text."
    }
    (ROOT / "08_qa/audit/candidate_review_index.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
