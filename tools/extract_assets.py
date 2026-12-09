"""Extract cooked assets with retoc; reuse a complete verified conversion.

This preserves source package paths. Shaders are excluded. Existing outputs are
only reused if every expected package has valid legacy header/export markers and
the source TOC hash matches the completed-conversion manifest.
"""
import hashlib
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import subprocess

from extract_all_texts import ROOT

ROW = re.compile(r"^\S+\s+(\w+)\s+(\w+)\s+(\d+)\s+(.+)$")
TAG = bytes.fromhex("c1832a9e")


def package_paths(index):
    paths = []
    for line in index.splitlines():
        match = ROW.match(line)
        if match and match[2] == "ExportBundleData":
            path = match[4]
            if not path.startswith("../../../"):
                raise ValueError("Unexpected package path")
            path = path[9:]
            if ".." in Path(path).parts:
                raise ValueError("Unsafe package path")
            paths.append(path)
    return paths


def check_packages(destination, paths):
    def verify(path):
        header = destination / path
        export = header.with_suffix(".uexp")
        if not header.exists() and header.with_suffix(".umap").exists():
            header = header.with_suffix(".umap")
        try:
            with header.open("rb") as stream:
                good_header = stream.read(4) == TAG
            with export.open("rb") as stream:
                stream.seek(-4, 2)
                good_export = stream.read(4) == TAG
            if not good_header or not good_export:
                return path
        except (OSError, ValueError):
            return path
        return None

    with ThreadPoolExecutor(max_workers=8) as workers:
        return [path for path in workers.map(verify, paths) if path is not None]


def main():
    project = json.loads((ROOT / "project.json").read_text(encoding="utf-8"))
    version = project["game"]["version"]
    paks = ROOT / "01_original" / version / "Cronos/Content/Paks"
    toc = paks / "Cronos-Windows.utoc"
    retoc = ROOT / "tools/bin/retoc.exe"
    destination = ROOT / "02_extracted" / version / "legacy_assets"
    audit = ROOT / "08_qa/audit"
    toc_hash = hashlib.sha256(toc.read_bytes()).hexdigest()
    index = subprocess.run([str(retoc), "list", str(toc), "--path", "--size"],
                           check=True, capture_output=True, encoding="utf-8").stdout
    (audit / "iostore_file_index.txt").write_text(index, encoding="utf-8-sig")
    paths = package_paths(index)
    manifest = audit / "legacy_asset_extraction.json"
    existing = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else {}
    bad = check_packages(destination, paths)
    if bad:
        print(f"Converting {len(paths)} source packages; {len(bad)} outputs missing/incomplete", flush=True)
        subprocess.run([str(retoc), "to-legacy", str(paks), str(destination),
                        "--no-shaders", "--no-script-objects"], check=True, cwd=ROOT)
        bad = check_packages(destination, paths)
    if bad:
        raise ValueError(f"{len(bad)} incomplete packages: {bad[:10]}")
    if existing and existing.get("toc_sha256") != toc_hash:
        raise ValueError("TOC changed; use a new version label/output directory")
    report = {
        "source": toc.relative_to(ROOT).as_posix(),
        "toc_sha256": toc_hash,
        "expected_packages": len(paths),
        "verified_package_headers_and_export_footers": len(paths),
        "incomplete_packages": bad,
        "tool": "retoc_cli 0.1.5",
        "tool_sha256": hashlib.sha256(retoc.read_bytes()).hexdigest(),
        "method": "retoc to-legacy --no-shaders --no-script-objects",
    }
    manifest.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()
