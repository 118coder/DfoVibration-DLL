"""Test a last-chunk variant: the final chunk may omit its nTags/tag block.

earthbreak.ani (v6) traces fine for chunks 0..4, then chunk5 has exactly
24 + 12 = 36 bytes left: `6*i32` plus `a, b, x, y` and no nTags field.  The
remaining 2 bytes look like a small trailer.

This script measures how many formerly-failing files that variant explains.
"""
from __future__ import annotations
import os, glob, struct, collections, json, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import dnf.ani as A

ROOT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_extract"
TAGS = A.TAG_SIZES


def walk(b, p, allow_tail_variants=True):
    """Chunk walker; returns ('ok', chunks, tail_used) or None."""
    n = len(b)
    chunks = 0
    while p < n:
        if p + 24 > n:
            return None
        start = p
        p += 24
        g = 0
        while p + 2 <= n and struct.unpack_from("<H", b, p)[0] == 0x000E:
            p += 26
            g += 1
            if g > 200:
                return None
        nt_pos = p + 12
        # variant: final chunk ends right after a,b,x,y (no nTags)
        if allow_tail_variants and p + 12 == n:
            return ("ok", chunks + 1, "no-tags")
        if nt_pos + 2 > n:
            return None
        nt = struct.unpack_from("<H", b, nt_pos)[0]
        if not (1 <= nt <= 16):
            return None
        q = p + 14
        for _ in range(nt):
            if q + 2 > n:
                return None
            t = struct.unpack_from("<H", b, q)[0]
            if t not in TAGS:
                return None
            q += 2 + TAGS[t]
            if q > n:
                return None
        chunks += 1
        if q == n:
            return ("ok", chunks, None)
        if allow_tail_variants and q + 2 == n:
            return ("ok", chunks, "2-byte")
        if q + 4 > n:
            return None
        p = q + 4
    return None


def main():
    fs = glob.glob(os.path.join(ROOT, "**", "*.ani"), recursive=True)
    print(f"files {len(fs):,}")
    gain = 0
    kinds = collections.Counter()
    examples = []
    for p in fs:
        b = open(p, "rb").read()
        a = A.parse(b)
        if a and a.consumed == len(b):
            continue
        h = A._header(b)
        if not h:
            continue
        ver, path, hdr, cnt = h
        base = hdr + 6 + cnt * 3
        got = None
        for d in list(range(0, 13)) + [24, 26, 52]:
            s = base + d
            if not (0 < s < len(b)):
                continue
            r = walk(b, s)
            if r:
                got = (d, r)
                break
        if got:
            gain += 1
            kinds[got[1][2]] += 1
            if len(examples) < 5:
                examples.append((os.path.relpath(p, ROOT), got))
    print(f"additional files explained: {gain:,}")
    print("tail variants used:", dict(kinds))
    for rel, got in examples:
        print("   ", rel, got)


main()
