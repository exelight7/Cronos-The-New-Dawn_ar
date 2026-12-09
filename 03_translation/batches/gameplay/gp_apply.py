"""Apply gameplay_and_interface translations (S4+). Every 03_translation/batches/gameplay/gp_tr/*.json file is a
{source: target} batch; all are merged and written into 03_translation/tables/game.csv (target column)
for rows in gp_rows.json. Re-runnable; progress = how many unique sources are covered.
Unique list (sorted by length) = gp_unique.json; continue from the first uncovered index."""
import csv
import glob
import json
from pathlib import Path

P = Path(__file__).resolve().parents[3]
T = P / "03_translation/batches/gameplay"
D = {}
for f in sorted(glob.glob(str(T / "gp_tr/*.json"))):
    D.update(json.load(open(f, encoding="utf-8")))
D = {k.replace("\r\n", "\n"): v.replace("\r\n", "\n") for k, v in D.items() if v}


class _Lookup(dict):
    """source -> target, matching \\r\\n and \\n alike; target keeps the source's line endings."""
    def __contains__(self, s):
        return dict.__contains__(self, s.replace("\r\n", "\n"))

    def __getitem__(self, s):
        t = dict.__getitem__(self, s.replace("\r\n", "\n"))
        return t.replace("\n", "\r\n") if "\r\n" in s else t


D = _Lookup(D)
rows_gp = json.load(open(T / "gp_rows.json", encoding="utf-8"))
keys = {(r["ns"], r["key"]) for r in rows_gp}
uniq = json.load(open(T / "gp_unique.json", encoding="utf-8"))
path = P / "03_translation/tables/game.csv"
rows = list(csv.DictReader(path.open(encoding="utf-8-sig", newline="")))
fields = list(rows[0].keys())
n = 0
for r in rows:
    if (r["namespace"], r["key"]) in keys and r["source"] in D:
        r["target"] = D[r["source"]]
        n += 1
with path.open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
first_gap = next((i for i, s in enumerate(uniq) if s not in D), len(uniq))
print("rows written: %d / %d | unique covered: %d / %d | first uncovered index: %d"
      % (n, len(rows_gp), sum(1 for s in uniq if s in D), len(uniq), first_gap))
