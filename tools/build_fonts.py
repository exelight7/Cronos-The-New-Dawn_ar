#!/usr/bin/env python3
"""build_fonts.py - merge the Arabic source font into every Latin UI font of Cronos.

For each raw .ufont in 02_extracted/<ver>/Cronos/Content/Game/UI/Fonts (Latin, no Arabic):
  CFF -> TrueType (cu2qu) if needed, then vendored font_merge.py --auto-scale --fit-metrics,
  then font_check (logical test pack must have 0 missing).
Output: 04_fonts/build/<stem>_ar.ttf  + 06_build/logs/fonts_build.json
Fonts that already contain Arabic (Handjet) or are CJK are skipped."""
import json
import subprocess
import sys
from pathlib import Path

from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable

ROOT = Path(__file__).resolve().parents[1]
VER = "installed_20261107"
SRC_DIR = ROOT / "02_extracted" / VER / "Cronos/Content/Game/UI/Fonts"
WORK = ROOT / "02_extracted" / VER / "fonts"
ARABIC = ROOT / "04_fonts/src/NotoNaskhArabicUI-Regular.ttf"
OUT = ROOT / "04_fonts/build"
V = ROOT / "tools/vendor/game-arabization"
SKIP_PREFIX = ("NotoSans", "Handjet")


def otf_to_ttf(src, dst):
    font = TTFont(str(src))
    order = font.getGlyphOrder()
    gs = font.getGlyphSet()
    quad = {}
    for name in order:
        tt = TTGlyphPen(gs)
        gs[name].draw(Cu2QuPen(tt, 1.0, reverse_direction=True))
        quad[name] = tt.glyph()
    font["loca"] = newTable("loca")
    font["glyf"] = glyf = newTable("glyf")
    glyf.glyphOrder = order
    glyf.glyphs = quad
    del font["CFF "]
    if "VORG" in font:
        del font["VORG"]
    glyf.compile(font)
    for name in order:  # left side bearing = xMin
        g = glyf[name]
        adv = font["hmtx"][name][0]
        font["hmtx"][name] = (adv, getattr(g, "xMin", 0) if g.numberOfContours else 0)
    maxp = newTable("maxp")
    maxp.tableVersion = 0x00010000
    for k, v in dict(maxZones=1, maxTwilightPoints=0, maxStorage=0, maxFunctionDefs=0, maxInstructionDefs=0,
                     maxStackElements=0, maxSizeOfInstructions=0, maxComponentElements=0).items():
        setattr(maxp, k, v)
    maxp.numGlyphs = len(order)
    font["maxp"] = maxp
    post = font["post"]
    post.formatType = 2.0
    post.extraNames, post.mapping, post.glyphOrder = [], {}, order
    font["head"].indexToLocFormat = 0
    font.sfntVersion = "\000\001\000\000"
    font.save(str(dst))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    log = {}
    for uf in sorted(SRC_DIR.glob("*.ufont")):
        stem = uf.stem
        if stem.startswith(SKIP_PREFIX):
            log[stem] = "skipped (CJK or already has Arabic)"
            continue
        base = WORK / (stem + ".ttf")
        t = TTFont(str(uf), lazy=True)
        if "CFF " in t:
            t.close()
            otf_to_ttf(uf, base)
        else:
            t.close()
            base.write_bytes(uf.read_bytes())
        dst = OUT / (stem + "_ar.ttf")
        m = subprocess.run([sys.executable, "-X", "utf8", str(V / "font_merge.py"), str(base), str(ARABIC),
                            "-o", str(dst), "--auto-scale", "--fit-metrics"], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if m.returncode:
            log[stem] = "MERGE FAILED: " + (m.stderr or m.stdout)[-400:]
            print(stem, "MERGE FAILED")
            continue
        c = subprocess.run([sys.executable, "-X", "utf8", str(V / "font_check.py"), str(dst), "--text",
                            str(ROOT / "08_qa/render_tests/pack.csv"), "--column", "logical"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        line = next((l for l in c.stdout.splitlines() if l.startswith("-- LOGICAL")), "?")
        log[stem] = {"merge": m.stdout.strip().splitlines()[-1], "check": line}
        print(stem, "|", line)
    (ROOT / "06_build/logs/fonts_build.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
