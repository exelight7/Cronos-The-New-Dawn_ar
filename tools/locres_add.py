#!/usr/bin/env python3
"""locres_add.py - ADD new namespace/key entries to a .locres v3 (S6).

Cronos asset texts (FText.Base / StringTable rows of player_asset_texts.csv) carry a
namespace+key but were never gathered into Game.locres. The runtime still looks every
FText up by (namespace, key) and accepts the localized string when the stored source
hash equals the hash of the asset's source string. So adding entries is enough - no
.uasset rewrite is needed for these rows.

  python -X utf8 tools/locres_add.py --selftest <file.locres>
      parse + re-serialize must be byte-identical; all key/source hashes recomputed
  python -X utf8 tools/locres_add.py add <in.locres> <rows.csv> -o <out.locres>
      rows.csv: namespace,key,source,target (rows with empty target are skipped;
      keys that already exist are replaced, new keys appended)"""
import argparse
import csv
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools/textlib"))
import locres_ar  # noqa: E402
import ue_hash  # noqa: E402

MOD = locres_ar.load()


def nshash(s):
    return 0 if s == "" else ue_hash.key_hash(s)


def parse(data):
    """-> (namespaces: [(ns, nshash, [[key, khash, srchash, idx]])], strings [[s, enc, rc]])"""
    if data[:16] != locres_ar.MAGIC or data[16] != 3:
        sys.exit("only locres v3 is supported")
    r = MOD.Reader(data)
    r.p = 17
    off = r.i64()
    r.u32()  # entries count
    nss = []
    for _ in range(r.u32()):
        nh = r.u32()
        ns, _ = r.fstring()
        keys = []
        for _ in range(r.u32()):
            kh = r.u32()
            k, _ = r.fstring()
            keys.append([k, kh, r.u32(), r.i32()])
        nss.append((ns, nh, keys))
    body_end = r.p
    r.p = off
    strings = []
    for _ in range(r.i32()):
        s, enc = r.fstring()
        strings.append([s, enc, r.i32()])
    if body_end != off or r.p != len(data):
        sys.exit("unexpected locres layout")
    return nss, strings


def fstr(s, enc=None):
    # UE writes an empty FString here as length 1 + NUL (as in the shipped Game.locres)
    return struct.pack("<i", 1) + bytes(1) if s == "" else MOD.w_fstring(s, enc)


def serialize(nss, strings):
    body = bytearray()
    body += struct.pack("<I", sum(len(k) for _, _, k in nss))
    body += struct.pack("<I", len(nss))
    for ns, nh, keys in nss:
        body += struct.pack("<I", nh) + fstr(ns)
        body += struct.pack("<I", len(keys))
        for k, kh, sh, idx in keys:
            body += struct.pack("<I", kh) + fstr(k) + struct.pack("<Ii", sh, idx)
    off = 16 + 1 + 8 + len(body)
    arr = bytearray(struct.pack("<i", len(strings)))
    for s, enc, rc in strings:
        arr += fstr(s, enc) + struct.pack("<i", rc)
    return bytes(locres_ar.MAGIC + b"\x03" + struct.pack("<q", off) + body + arr)


def add(data, rows):
    """rows: iterable of (ns, key, source, target). Returns (bytes, added, replaced)."""
    nss, strings = parse(data)
    index = {}
    for ni, (ns, _, keys) in enumerate(nss):
        for ki, e in enumerate(keys):
            index[(ns, e[0])] = (ni, ki)
    by_text = {}
    for i, (s, _, _) in enumerate(strings):
        by_text.setdefault(s, i)
    ns_pos = {ns: i for i, (ns, _, _) in enumerate(nss)}

    def string_idx(t):
        if t in by_text:
            strings[by_text[t]][2] += 1
            return by_text[t]
        strings.append([t, None, 1])
        by_text[t] = len(strings) - 1
        return by_text[t]

    added = replaced = 0
    for ns, key, src, tgt in rows:
        if not tgt:
            continue
        sh = ue_hash.source_hash(src)
        if (ns, key) in index:
            ni, ki = index[(ns, key)]
            e = nss[ni][2][ki]
            strings[e[3]][2] -= 1
            e[2], e[3] = sh, string_idx(tgt)
            replaced += 1
            continue
        if ns not in ns_pos:
            nss.append((ns, nshash(ns), []))
            ns_pos[ns] = len(nss) - 1
        keys = nss[ns_pos[ns]][2]
        keys.append([key, ue_hash.key_hash(key), sh, string_idx(tgt)])
        index[(ns, key)] = (ns_pos[ns], len(keys) - 1)
        added += 1
    # drop strings no longer referenced (refcount 0) and remap
    keep = [i for i, s in enumerate(strings) if s[2] > 0]
    remap = {old: new for new, old in enumerate(keep)}
    for _, _, keys in nss:
        for e in keys:
            e[3] = remap[e[3]]
    strings = [strings[i] for i in keep]
    return serialize(nss, strings), added, replaced


def selftest(path):
    data = Path(path).read_bytes()
    nss, strings = parse(data)
    if serialize(nss, strings) != data:
        sys.exit("FAIL: re-serialize differs")
    bad_ns = sum(nh != nshash(ns) for ns, nh, _ in nss)
    bad_k = sum(e[1] != ue_hash.key_hash(e[0]) for _, _, ks in nss for e in ks)
    n = sum(len(ks) for _, _, ks in nss)
    print("OK roundtrip | namespaces %d (bad hash %d) | keys %d (bad hash %d)" % (len(nss), bad_ns, n, bad_k))
    if bad_ns or bad_k:
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest")
    sub = ap.add_subparsers(dest="cmd")
    a_add = sub.add_parser("add")
    a_add.add_argument("locres")
    a_add.add_argument("rows")
    a_add.add_argument("-o", required=True)
    a = ap.parse_args()
    if a.selftest:
        return selftest(a.selftest)
    if a.cmd == "add":
        rows = [(r["namespace"], r["key"], r["source"], r.get("target", ""))
                for r in csv.DictReader(open(a.rows, encoding="utf-8-sig"))]
        out, added, replaced = add(Path(a.locres).read_bytes(), rows)
        Path(a.o).write_bytes(out)
        print("added %d, replaced %d -> %s" % (added, replaced, a.o))
        return
    ap.print_help()


if __name__ == "__main__":
    main()
