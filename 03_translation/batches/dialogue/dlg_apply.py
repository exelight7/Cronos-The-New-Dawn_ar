"""Apply dialogue translations (Cronos, Dialog.locres -> 03_translation/tables/dialogue.csv).

Dialogue is NOT deduplicated: the same English line may need different Arabic depending on
speaker/addressee (style guide §4), so batches are keyed by the row KEY, not by the source text.

  batches : 03_translation/batches/dialogue/dlg_tr/dNN.json  =  {"Text_8EECADDD": "<logical Arabic>", ...}
  order   : dlg_rows.json (index, key, source) in table order; translate in index ranges, e.g. 0-149
  run     : python -X utf8 03_translation/batches/dialogue/dlg_apply.py
Prints rows written and the first untranslated index (the resume point)."""
import csv
import glob
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
P = HERE.parents[2]
D = {}
for f in sorted(glob.glob(str(HERE / "dlg_tr/*.json"))):
    D.update({k: v for k, v in json.load(open(f, encoding="utf-8")).items() if v})
rows_idx = json.load(open(HERE / "dlg_rows.json", encoding="utf-8"))
path = P / "03_translation/tables/dialogue.csv"
rows = list(csv.DictReader(path.open(encoding="utf-8-sig", newline="")))
fields = list(rows[0].keys())
n = 0
for r in rows:
    t = D.get(r["key"])
    if t:
        src = r["source"]
        if "\r\n" in src and "\r\n" not in t:
            t = t.replace("\n", "\r\n")
        lead = src[: len(src) - len(src.lstrip())]
        trail = src[len(src.rstrip()):]
        t = lead + t.strip() + trail  # keep source edge whitespace (audit: whitespace)
        r["target"] = t
        n += 1
with path.open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
first_gap = next((r["i"] for r in rows_idx if r["key"] not in D), len(rows_idx))
print("dialogue rows written: %d / %d | first untranslated index: %d" % (n, len(rows_idx), first_gap))
