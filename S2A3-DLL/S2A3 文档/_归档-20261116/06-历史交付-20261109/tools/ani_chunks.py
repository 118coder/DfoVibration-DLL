"""Unified chunk walker for .ani.

Insight: the `0x0E`/`0x0F` values seen between chunks are not two unrelated
families.  A chunk is

    6 * i32
    while u16 == 0x000E:  6 more i32
    u16 a; u16 b; i32 x; i32 y; u16 nTags; tag[nTags]

so a chunk with zero groups is 44 bytes (the "record family") and a chunk with
one group is 70 bytes.  Chunks are separated by a 4-byte (index, type) marker.

This script measures how many files the unified walker explains.
"""
from __future__ import annotations
import os, glob, struct, collections, json, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dnf.ani import TAG_SIZES, _header

ROOT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_extract"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\ani_probe"


def walk_chunks(b, p, sizes):
    n = len(b)
    chunks = 0
    while p < n:
        if p + 24 > n:
            return None
        p += 24
        guard = 0
        while p + 2 <= n and struct.unpack_from("<H", b, p)[0] == 0x000E:
            p += 2 + 24
            guard += 1
            if guard > 200 or p > n:
                return None
        if p + 14 > n:
            return None
        ntags = struct.unpack_from("<H", b, p + 12)[0]
        if not (1 <= ntags <= 16):
            return None
        q = p + 14
        for _ in range(ntags):
            if q + 2 > n:
                return None
            t = struct.unpack_from("<H", b, q)[0]
            if t not in sizes:
                return None
            q += 2 + sizes[t]
            if q > n:
                return None
        chunks += 1
        if chunks > 4000:
            return None
        if q == n:
            return chunks
        if q + 4 > n:
            return None
        p = q + 4          # separator: u16 index, u16 type
    return chunks if p == n else None


def main():
    os.makedirs(OUT, exist_ok=True)
    fs = glob.glob(os.path.join(ROOT, "**", "*.ani"), recursive=True)
    print(f"files {len(fs):,}")
    ok = 0
    starts = collections.Counter()
    chunks_total = 0
    fail = []
    for p in fs:
        b = open(p, "rb").read()
        h = _header(b)
        if not h:
            continue
        ver, path, hdr, cnt = h
        base = hdr + 6 + cnt * 3
        got = None
        for d in list(range(0, 13)) + [24, 26, 52]:
            s = base + d
            if not (0 < s < len(b)):
                continue
            r = walk_chunks(b, s, TAG_SIZES)
            if r:
                got = (d, r)
                break
        if got:
            ok += 1
            starts[got[0]] += 1
            chunks_total += got[1]
        elif len(fail) < 5:
            fail.append((os.path.relpath(p, ROOT), len(b), base))
    print(f"unified chunk walker ok: {ok:,} ({100*ok/len(fs):.1f}%)")
    print(f"chunks parsed: {chunks_total:,}")
    print("start offsets:", dict(starts.most_common(8)))
    for rel, n, bs in fail:
        print("   still failing:", rel, n, bs)
    with open(os.path.join(OUT, "chunks.json"), "w") as f:
        json.dump({"ok": ok, "total": len(fs), "chunks": chunks_total,
                   "starts": dict(starts)}, f, indent=1)


main()
