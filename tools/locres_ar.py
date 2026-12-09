#!/usr/bin/env python3
"""locres_ar.py - run the vendored game-arabization locres_tool.py with the corrected
modern .locres magic (D-003). Same subcommands: info / roundtrip / export / import.

    python -X utf8 tools/locres_ar.py roundtrip <file.locres>
    python -X utf8 tools/locres_ar.py import <orig.locres> <table.csv> -o <out.locres>

The vendored tool is not modified (AGENTS.md: do not modify tools/vendor/)."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAGIC = bytes.fromhex("0e147475674a03fc4a15909dc3377f1b")


def load():
    spec = importlib.util.spec_from_file_location(
        "skill_locres", ROOT / "tools/vendor/game-arabization/locres_tool.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.MAGIC = MAGIC
    return mod


if __name__ == "__main__":
    load().main()
