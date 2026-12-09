#!/usr/bin/env python3
"""build_patch.py - full Arabic patch build for Cronos (D-011 logical, D-012 fonts).

  python -X utf8 tools/build_patch.py [--overlay CSV] [--out NAME]

Steps (all from 02_extracted originals + 03_translation tables, never from the game folder):
  1. Game.locres and Dialog.locres (en culture): byte-identical roundtrip check.
  2. targets from 03_translation/tables/game.csv and dialogue.csv, restricted to the
     player scope (00_admin/player_text_scope.csv). Text is LOGICAL Arabic (no ar_shape, D-011).
     --overlay CSV (namespace,key,target) applies extra targets on top (used for tests).
  3. l10n_audit gate on all filled targets (ERROR -> stop).
  4. import into 06_build/stage/<pak_stem>/... with tools/locres_ar.py (keys and hashes kept).
  5. merged UI fonts (04_fonts/build/*_ar.ttf from tools/build_fonts.py) swapped into .ufont.
  6. repak pack V11, mount ../../../  ->  07_patch/Cronos/Content/Paks/<pak_stem>.pak
Writes 06_build/logs/patch_build.json (counts + sha256). Does not touch the game folder.
  4b. (S6) keyed asset texts (player_asset_texts.csv rows listed in
      03_translation/batches/assets/as_rows.json) are ADDED as new entries to the staged
      Game.locres by tools/locres_add.py (source hash = asset source string), after their own
      audit gate. Credits / FText.Invariant rows still need a .uasset writer."""
import argparse
import csv
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import locres_ar  # noqa: E402

VER = "installed_20261107"
EXT = ROOT / "02_extracted" / VER
V = ROOT / "tools/vendor/game-arabization"
REPAK = ROOT / "tools/bin/repak/repak.exe"
TARGETS = [  # (locres rel path, table, scope prefix)
    ("Cronos/Content/Localization/Game/en/Game.locres", "03_translation/tables/game.csv", "game"),
    ("Cronos/Content/Localization/Dialog/en/Dialog.locres", "03_translation/tables/dialogue.csv", "dialogue"),
]
FONT_DIR = "Cronos/Content/Game/UI/Fonts"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def run(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit("FAILED: %s\n%s%s" % (" ".join(map(str, cmd)), r.stdout[-2000:], r.stderr[-2000:]))
    return r.stdout


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--overlay", help="CSV with namespace,key,target applied over the tables (tests)")
    ap.add_argument("--out", default="zz_Arabic_P", help="pak stem (default zz_Arabic_P)")
    ap.add_argument("--no-audit", action="store_true", help="skip the audit gate (pipeline tests with synthetic strings only)")
    a = ap.parse_args()

    stage = ROOT / "06_build/stage" / a.out
    if stage.exists():
        shutil.rmtree(stage)
    text_dir = ROOT / "06_build/text"
    text_dir.mkdir(parents=True, exist_ok=True)
    scope = {r["player_id"] for r in csv.DictReader((ROOT / "00_admin/player_text_scope.csv").open(encoding="utf-8-sig"))}
    overlay = {}
    if a.overlay:
        for r in csv.DictReader(Path(a.overlay).open(encoding="utf-8-sig")):
            if r.get("target"):
                overlay[(r["namespace"], r["key"])] = r["target"]
    mod = locres_ar.load()
    log = {"pak_stem": a.out, "overlay": a.overlay, "locres": {}, "fonts": []}

    for rel, table, prefix in TARGETS:
        src = EXT / rel
        raw = src.read_bytes()
        if mod.Locres(raw).build() != raw:
            sys.exit("roundtrip differs: %s" % rel)
        rows, filled, out_scope = [], 0, 0
        for r in csv.DictReader((ROOT / table).open(encoding="utf-8-sig")):
            t = overlay.get((r["namespace"], r["key"]), r.get("target", "") or "")
            pid = "%s|%s|%s" % (prefix, r["namespace"], r["key"])
            if t and pid not in scope and (r["namespace"], r["key"]) not in overlay:
                out_scope += 1   # editor rows outside the player scope are never injected
                t = ""
            filled += bool(t)
            rows.append({"id": pid, "namespace": r["namespace"], "key": r["key"], "source": r["source"], "target": t})
        build_csv = text_dir / ("build_" + Path(table).name)
        with build_csv.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["id", "namespace", "key", "source", "target"])
            w.writeheader()
            w.writerows(rows)
        if filled and not a.no_audit:
            audit_in = text_dir / ("audit_" + Path(table).name)
            with audit_in.open("w", encoding="utf-8-sig", newline="") as f:
                w = csv.DictWriter(f, fieldnames=["id", "source", "target"])
                w.writeheader()
                w.writerows({"id": r["id"], "source": r["source"], "target": r["target"]} for r in rows if r["target"])
            run([sys.executable, "-X", "utf8", V / "l10n_audit.py", audit_in, "--id-col", "id",
                 "--glossary", ROOT / "03_translation/glossary.csv",
                 "--report", ROOT / ("08_qa/audit/patch_audit_%s.md" % prefix)])
        dst = stage / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        out = run([sys.executable, "-X", "utf8", ROOT / "tools/locres_ar.py", "import", src, build_csv, "-o", dst])
        log["locres"][rel] = {"rows": len(rows), "translated": filled, "out_of_scope_dropped": out_scope,
                              "import": out.strip().splitlines()[-1] if out.strip() else "",
                              "sha256_in": sha(src), "sha256_out": sha(dst)}
        print("%s: %d rows, %d translated" % (rel, len(rows), filled))

    # 4b. keyed asset texts -> new Game.locres entries (S6)
    as_ids = set(json.load(open(ROOT / "03_translation/batches/assets/as_rows.json", encoding="utf-8")))
    as_rows = [r for r in csv.DictReader((ROOT / "03_translation/tables/player_asset_texts.csv").open(encoding="utf-8-sig"))
               if r["id"] in as_ids and r["id"] in scope and r.get("target")]
    if as_rows:
        if not a.no_audit:
            audit_in = text_dir / "audit_player_asset_texts.csv"
            with audit_in.open("w", encoding="utf-8-sig", newline="") as f:
                w = csv.DictWriter(f, fieldnames=["id", "source", "target"])
                w.writeheader()
                w.writerows({"id": r["id"], "source": r["source"], "target": r["target"]} for r in as_rows)
            run([sys.executable, "-X", "utf8", V / "l10n_audit.py", audit_in, "--id-col", "id",
                 "--glossary", ROOT / "03_translation/glossary.csv",
                 "--report", ROOT / "08_qa/audit/patch_audit_assets.md"])
        add_csv = text_dir / "build_asset_locres_add.csv"
        with add_csv.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["namespace", "key", "source", "target"])
            w.writeheader()
            w.writerows({k: r[k] for k in ("namespace", "key", "source", "target")} for r in as_rows)
        game_rel = TARGETS[0][0]
        out = run([sys.executable, "-X", "utf8", ROOT / "tools/locres_add.py", "add", stage / game_rel, add_csv,
                   "-o", stage / game_rel])
        log["asset_locres_add"] = {"rows": len(as_rows), "result": out.strip().splitlines()[-1],
                                   "sha256_out": sha(stage / game_rel)}
        log["locres"][game_rel]["sha256_out"] = sha(stage / game_rel)
        print("asset texts: " + out.strip().splitlines()[-1])

    fonts = sorted((ROOT / "04_fonts/build").glob("*_ar.ttf"))
    if not fonts:
        run([sys.executable, "-X", "utf8", ROOT / "tools/build_fonts.py"])
        fonts = sorted((ROOT / "04_fonts/build").glob("*_ar.ttf"))
    for ttf in fonts:
        rel = "%s/%s.ufont" % (FONT_DIR, ttf.stem[:-3])
        orig = EXT / rel
        if not orig.exists():
            continue
        out = stage / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        run([sys.executable, "-X", "utf8", V / "ue_font_swap.py", "swap", orig, ttf, "-o", out])
        log["fonts"].append({"path": rel, "sha256": sha(out)})
    print("fonts: %d" % len(log["fonts"]))

    pak = ROOT / "07_patch/Cronos/Content/Paks" / (a.out + ".pak")
    pak.parent.mkdir(parents=True, exist_ok=True)
    if pak.exists():
        pak.unlink()
    run([REPAK, "pack", "--version", "V11", "--mount-point", "../../../", stage, pak])
    entries = run([REPAK, "list", pak]).split()
    expected = len(TARGETS) + len(log["fonts"])
    if len(entries) != expected:
        sys.exit("pak has %d entries, expected %d" % (len(entries), expected))
    log.update(pak=str(pak.relative_to(ROOT)), pak_sha256=sha(pak), pak_entries=entries)
    (ROOT / "06_build/logs").mkdir(parents=True, exist_ok=True)
    (ROOT / "06_build/logs/patch_build.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
    print("OK %s (%d entries)" % (pak.relative_to(ROOT), len(entries)))


if __name__ == "__main__":
    main()
