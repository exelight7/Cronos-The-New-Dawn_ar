#!/usr/bin/env python3
"""build_render_test.py - phase C render test (game-arabization T01..T14) for Cronos.

Puts the LOGICAL (un-shaped) test strings from 08_qa/render_tests/pack.csv into
main-menu keys of the English Game.locres, then packs a V11 zz_Arabic_P.pak.
Only text changes; no font change (one variable at a time).

Output: 07_patch/Cronos/Content/Paks/zz_ArabicTest_P.pak  (+ build log json)
Install for the test: copy that .pak into <game>/Cronos/Content/Paks/ ; remove it after."""
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import locres_ar  # noqa: E402

VER = "installed_20261107"
REL = "Cronos/Content/Localization/Game/en/Game.locres"
SRC = ROOT / "02_extracted" / VER / REL
PACK = ROOT / "08_qa/render_tests/pack.csv"
STAGE = ROOT / "06_build/stage/zz_ArabicTest_P"
OUT = ROOT / "07_patch/Cronos/Content/Paks/zz_ArabicTest_P.pak"
REPAK = ROOT / "tools/bin/repak/repak.exe"

# key -> test id (what the operator should look for on screen)
MAP = {
    "ui.menu.main.newgame": "T01",
    "ui.menu.main.continue": "T05",
    "ui.menu.main.load": "T06",
    "ui.menu.main.settings": "T09",
    "ui.main.menu.extras": "T10",
    "ui.menu.main.credits": "T02",
    "ui.menu.main.quit": "T03",
    "ui.menu.main.agreements": "T04",
    "ui.menu.main.levels": "T13",
    "ui.menu.main.newgameplus": "T08",
    "ui.dialog.askquit.info": "T11",
    "ui.dialog.askquit.warning": "T12",
}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    tests = {r["id"]: r["logical"] for r in csv.DictReader(PACK.open(encoding="utf-8-sig"))}
    mod = locres_ar.load()
    raw = SRC.read_bytes()
    if mod.Locres(raw).build() != raw:
        sys.exit("roundtrip differs: " + str(SRC))
    table = ROOT / "06_build/text/render_test.csv"
    table.parent.mkdir(parents=True, exist_ok=True)
    rows, hit = [], set()
    for r in csv.DictReader((ROOT / "03_translation/tables/game.csv").open(encoding="utf-8-sig")):
        t = ""
        if r["namespace"] == "Menu_ST" and r["key"] in MAP:
            t = tests[MAP[r["key"]]]
            hit.add(r["key"])
        rows.append({"namespace": r["namespace"], "key": r["key"], "source": r["source"], "target": t})
    missing = sorted(set(MAP) - hit)
    if missing:
        sys.exit("keys not found: %s" % missing)
    with table.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["namespace", "key", "source", "target"])
        w.writeheader()
        w.writerows(rows)
    dst = STAGE / REL
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/locres_ar.py"), "import",
                    str(SRC), str(table), "-o", str(dst)], check=True)
    fonts = []
    if "--fonts" in sys.argv:  # step 2 of phase C: same text, Arabic-merged UI fonts (tools/build_fonts.py)
        for ttf in sorted((ROOT / "04_fonts/build").glob("*_ar.ttf")):
            stem = ttf.stem[:-3]
            rel = "Cronos/Content/Game/UI/Fonts/%s.ufont" % stem
            orig = ROOT / "02_extracted" / VER / rel
            if not orig.exists():
                continue
            out = STAGE / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/vendor/game-arabization/ue_font_swap.py"),
                            "swap", str(orig), str(ttf), "-o", str(out)], check=True)
            fonts.append(rel)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if OUT.exists():
        OUT.unlink()
    subprocess.run([str(REPAK), "pack", "--version", "V11", "--mount-point", "../../../",
                    str(STAGE), str(OUT)], check=True)
    listing = subprocess.run([str(REPAK), "list", str(OUT)], capture_output=True, text=True, check=True).stdout.split()
    log = {"source_locres": str(SRC.relative_to(ROOT)), "source_sha256": sha(SRC),
           "patched_locres_sha256": sha(dst), "pak": str(OUT.relative_to(ROOT)), "pak_sha256": sha(OUT),
           "pak_entries": listing, "mapping": MAP}
    (ROOT / "06_build/logs").mkdir(parents=True, exist_ok=True)
    (ROOT / "06_build/logs/render_test_build.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
    print("OK", OUT, "entries:", listing)


if __name__ == "__main__":
    main()
