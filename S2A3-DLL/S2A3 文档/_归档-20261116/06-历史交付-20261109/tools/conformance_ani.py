"""Conformance check for .ani: implement all four families from docs/formats/ani.md only.

Deliberately does not import dnf.ani.  Every constant (tag sizes, record size,
26-byte group stride, prefix candidates) is taken from the spec.

Expected: ~90.1% of the 122,347 files parsed exactly to EOF, matching the
coverage the spec claims.

Run:  conformance_ani.py [limit]
"""
from __future__ import annotations
import collections, glob, os, struct, sys

EXTRACT = os.environ.get("DNF_EXTRACT", os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "pvf_extract")))

# docs/formats/ani.md §2.3 tag table
TAGS = {0x07: 8, 0x08: 4, 0x09: 4, 0x0A: 1, 0x0B: 2, 0x0C: 4, 0x0D: 2, 0x17: 4}
REC = 44          # §2.5 fixed 44-byte record
MARK = 4          # §2.5 4-byte separator
GROUP = 26        # §2.9 u16 0x0E + 6*i32


def header(d):
    """§2.1: u16 version, u16 pad, u32 pathLen, path[pathLen] -> (hdr, count)."""
    if len(d) < 8:
        return None
    ver, _pad = struct.unpack_from("<HH", d, 0)
    if not (1 <= ver <= 0x40):
        return None
    plen = struct.unpack_from("<I", d, 4)[0]
    if not (3 <= plen <= 400) or 8 + plen > len(d):
        return None
    if not all(32 <= c < 127 for c in d[8:8 + plen]):
        return None
    hdr = 8 + plen
    if hdr + 2 > len(d):
        return None
    return hdr, struct.unpack_from("<H", d, hdr)[0]


def walk_frames(d, p):
    """§2.2 frame: u16 image, i32 x, i32 y, u16 nTags, tag*, u32 link (absent on last)."""
    n = len(d)
    while True:
        if p == n:
            return True
        if p + 12 > n:
            return False
        nt = struct.unpack_from("<H", d, p + 10)[0]
        if not (1 <= nt <= 64):
            return False
        q = p + 12
        for _ in range(nt):
            if q + 2 > n:
                return False
            t = struct.unpack_from("<H", d, q)[0]
            if t not in TAGS:
                return False
            q += 2 + TAGS[t]
            if q > n:
                return False
        if q == n:
            return True
        if q + 4 > n:
            return False
        p = q + 4


def walk_records(d, p):
    """§2.5 record: 6*i32, u16 a, u16 b, 2*i32, u16 nTags, tag* = 44 B; 4-byte markers."""
    n = len(d)
    while True:
        if p + REC > n:
            return False
        q = p + 36
        nt = struct.unpack_from("<H", d, q)[0]
        if not (1 <= nt <= 16):
            return False
        q += 2
        for _ in range(nt):
            if q + 2 > n:
                return False
            t = struct.unpack_from("<H", d, q)[0]
            if t not in TAGS:
                return False
            q += 2 + TAGS[t]
            if q > n:
                return False
        if q != p + REC:
            return False
        p = q
        if p == n:
            return True
        if p + MARK > n:
            return False
        p += MARK


def walk_chunks(d, p):
    """§2.9 chunk: 6*i32, while u16==0x0E consume 6*i32, then a,b,x,y,nTags,tag*; 4-byte markers."""
    n = len(d)
    while True:
        if p + 24 > n:
            return False
        p += 24
        guard = 0
        while p + 2 <= n and struct.unpack_from("<H", d, p)[0] == 0x000E:
            p += 2 + 24
            guard += 1
            if guard > 200 or p > n:
                return False
        if p + 14 > n:
            return False
        nt = struct.unpack_from("<H", d, p + 12)[0]
        if not (1 <= nt <= 16):
            return False
        q = p + 14
        for _ in range(nt):
            if q + 2 > n:
                return False
            t = struct.unpack_from("<H", d, q)[0]
            if t not in TAGS:
                return False
            q += 2 + TAGS[t]
            if q > n:
                return False
        if q == n:
            return True
        if q + 4 > n:
            return False
        p = q + 4


def walk_groups(d, p):
    """§2.6 group family: [2-byte count | 24-byte prologue] + groups + a,b,x,y,nTags,tag*."""
    n = len(d)
    while p < n:
        while p + 2 <= n and struct.unpack_from("<H", d, p)[0] == 0x000E:
            p += GROUP
            if p > n:
                return False
        if p + 14 > n:
            return False
        nt = struct.unpack_from("<H", d, p + 12)[0]
        if not (1 <= nt <= 16):
            return False
        q = p + 14
        for _ in range(nt):
            if q + 2 > n:
                return False
            t = struct.unpack_from("<H", d, q)[0]
            if t not in TAGS:
                return False
            q += 2 + TAGS[t]
            if q > n:
                return False
        p = q
    return p == n


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    files = glob.glob(os.path.join(EXTRACT, "**", "*.ani"), recursive=True)
    if limit:
        files = files[:limit]
    fam = collections.Counter()
    total = 0
    for path in files:
        d = open(path, "rb").read()
        h = header(d)
        if not h:
            continue
        total += 1
        hdr, cnt = h
        # §2.7 prefix candidates: base in {4,6} + count*3, each optionally +26
        starts = []
        for base in (6, 4):
            s = hdr + base + cnt * 3
            starts += [s, s + 26]
        done = False
        for s in starts:
            if not (0 <= s < len(d)):
                continue
            for name, fn in (("frames", walk_frames), ("records", walk_records)):
                if fn(d, s):
                    fam[name] += 1
                    done = True
                    break
            if done:
                break
        if done:
            continue
        # chunk family scans a wider start window (§2.9)
        base = hdr + 6 + cnt * 3
        for dd in list(range(0, 13)) + [24, 26, 52]:
            s = base + dd
            if 0 < s < len(d) and walk_chunks(d, s):
                fam["chunks"] += 1
                done = True
                break
        if done:
            continue
        for dd in range(0, 41):
            s = base + dd
            if not (0 < s < len(d)):
                break
            if walk_groups(d, s):
                fam["groups"] += 1
                break

    ok = sum(fam.values())
    print(f"含合法头的 .ani: {total:,}")
    for k, v in fam.most_common():
        print(f"  {k:<8} {v:>7,}")
    print(f"精确落 EOF 合计: {ok:,} / {total:,} = {100.0*ok/max(1,total):.1f}%")
    print("文档声称: 90.1%（110,250 / 122,347）")


if __name__ == "__main__":
    main()
