"""Read-only AI startup: scope integrity, workspace layout, navigation and locks.

Does not verify original archive hashes, translate, build, repair or claim files.
Works from any current directory. Exit 0 means checks passed, not permission to edit.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
import agent_map

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ["AGENTS.md", "CLAUDE.md", "README.md", "STATUS.md", "project.json",
            "00_admin/FILE_MAP.md", "00_admin/AI_WORKFLOW.md", "00_admin/DECISIONS.md",
            "00_admin/prompts/START_AGENT_AR.md", "00_admin/sessions/tech.md",
            "tools/ar_guard.py", "tools/l10n_ws.py", "tools/agent_map.py"]


def inspect_paths(root, paths):
    errors = []
    for relative in paths:
        path = (root / relative).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file():
            errors.append(f"Missing or invalid navigation file: {relative}")
    return errors


def diagnose():
    errors = inspect_paths(ROOT, REQUIRED)
    warnings = []
    report = {"schema": "cronos-agent-doctor-1", "checked_at_utc": datetime.now(timezone.utc).isoformat(),
              "project_root": str(ROOT), "read_only": True, "errors": errors, "warnings": warnings}
    try:
        manifest, scope, loaded = agent_map.load_map()
        report["player_scope"] = agent_map.inspect_map(manifest, scope, loaded)
        errors.extend(report["player_scope"]["errors"])
        report["capabilities"] = manifest["capabilities"]
        report["evidence"] = [{**item, "exists": (ROOT / item["file"]).is_file()}
                              for item in manifest.get("evidence_index", [])]
        for item in report["evidence"]:
            if not item["exists"]:
                warnings.append("Historical evidence unavailable: " + item["file"])
    except (OSError, ValueError, KeyError) as exc:
        errors.append("Player map: " + str(exc))
    try:
        result = subprocess.run([sys.executable, "-B", "-X", "utf8", str(ROOT / "tools/l10n_ws.py"),
                                 "check", "--strict"], cwd=ROOT, capture_output=True,
                                text=True, encoding="utf-8", timeout=60)
        report["workspace_check"] = {"exit_code": result.returncode,
                                     "output": (result.stdout + result.stderr).strip()}
        if result.returncode:
            errors.append("Workspace strict check failed; see workspace_check.output")
    except (OSError, subprocess.TimeoutExpired) as exc:
        errors.append("Workspace check could not finish: " + str(exc))
    locks = []
    for path in sorted((ROOT / "00_admin/locks").glob("*.json")):
        try:
            lock = json.loads(path.read_text(encoding="utf-8-sig"))
            locks.append({key: lock.get(key) for key in ("session", "claims", "started", "note")})
        except (OSError, ValueError) as exc:
            errors.append(f"Cannot read lock {path.name}: {exc}")
    report["active_locks"] = locks
    if locks:
        warnings.append("Active claims exist; check exact paths before starting a writing session.")
    try:
        status = (ROOT / "STATUS.md").read_text(encoding="utf-8-sig")
        match = re.search(r"<!-- NEXT -->(.*?)<!-- /NEXT -->", status, re.S)
        report["last_handoff"] = match.group(1).strip() if match else None
        if not match:
            warnings.append("STATUS.md has no NEXT handoff block")
    except OSError as exc:
        errors.append(str(exc))
    report["ok"] = not errors
    report["meaning"] = "Integrity and layout checks only; no edit authorization or Arabic patch certification."
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Machine-readable full report")
    args = parser.parse_args()
    report = diagnose()
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"AI startup: {'PASS' if report['ok'] else 'FAIL'} | {len(report['errors'])} errors")
        scope = report.get("player_scope", {})
        print(f"Player records: {scope.get('player_records', '?')} | translated: {scope.get('translated', '?')}")
        print(f"Active claims: {len(report['active_locks'])}")
        for label in ("errors", "warnings"):
            for message in report[label]:
                print(label.upper() + ": " + message)
        print("NEXT: " + (report.get("last_handoff") or "Read STATUS.md"))
        print("Guide: 00_admin/AI_WORKFLOW.md | Categories: tools/agent_map.py overview")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
