"""Apply asset-text translations (S6) to 03_translation/tables/player_asset_texts.csv.

Only rows that tools/locres_add.py can inject are eligible (as_rows.json): keyed FText /
StringTable rows whose key is not already in Game.locres and whose namespace is not a
mis-read locres key. Translation memory = game.csv + dialogue.csv targets (same source ->
same Arabic), then every as_tr/*.json batch ({source: target}) on top.
batch value null = keep English on purpose (debug/cheat menus, internal ids,
Polish in-world signs). as_unique.json = sources still needing a human/AI translation, sorted by length.
  run: python -X utf8 03_translation/batches/assets/as_apply.py"""
import csv
import glob
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
P = HERE.parents[2]
norm = lambda s: s.replace("\r\n", "\n")
TM = {}
for t in ("game.csv", "dialogue.csv"):
    for r in csv.DictReader((P / "03_translation/tables" / t).open(encoding="utf-8-sig")):
        if r.get("target"):
            TM.setdefault(norm(r["source"]), norm(r["target"]))
D = dict(TM)
SEEN = set(TM)  # sources decided: translated, or null = intentionally left English
for f in sorted(glob.glob(str(HERE / "as_tr/*.json"))):
    b = json.load(open(f, encoding="utf-8"))
    SEEN.update(norm(k) for k in b)
    D.update({norm(k): norm(v) for k, v in b.items() if v})
ids = set(json.load(open(HERE / "as_rows.json", encoding="utf-8")))
uniq = json.load(open(HERE / "as_unique.json", encoding="utf-8"))
path = P / "03_translation/tables/player_asset_texts.csv"
rows = list(csv.DictReader(path.open(encoding="utf-8-sig", newline="")))
fields = list(rows[0].keys())
n = 0
for r in rows:
    if r["id"] in ids and norm(r["source"]) in D:
        t = D[norm(r["source"])]
        src = r["source"]
        if "\r\n" in src:
            t = t.replace("\n", "\r\n")
        lead, trail = src[: len(src) - len(src.lstrip())], src[len(src.rstrip()):]
        r["target"] = lead + t.strip() + trail
        n += 1
with path.open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
done = sum(1 for s in uniq if norm(s) in SEEN)
gap = next((i for i, s in enumerate(uniq) if norm(s) not in SEEN), len(uniq))
print("asset rows written: %d / %d eligible | unique to translate covered: %d / %d | first uncovered index: %d"
      % (n, len(ids), done, len(uniq), gap))
