"""Recover the still-failing .ani files by scanning the body start offset.

Both known families assume the body begins at `hdr + 6 + count*3`.  For the
remaining files that assumption may be wrong, so try every offset in 0..64 for
both the frame family and the 44-byte-record family and record which
(family, offset) pair explains each file.
"""
from __future__ import annotations
import os, glob, struct, collections, json

ROOT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_extract"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\ani_probe"
TAGS = {0x07: 8, 0x08: 4, 0x09: 4, 0x0A: 1, 0x0B: 2, 0x0C: 4, 0x0D: 2, 0x17: 4}
REC, MARK = 44, 4


def header(b):
    if len(b) < 8:
        return None
    ver, pad = struct.unpack_from("<HH", b, 0)
    if ver > 0x40:
        return None
    plen = struct.unpack_from("<I", b, 4)[0]
    if not (3 <= plen <= 400) or 8 + plen > len(b):
        return None
    if not all(32 <= c < 127 for c in b[8:8 + plen]):
        return None
    return 8 + plen, ver


def walk_frames(b, pos):
    n = len(b)
    f = 0
    while True:
        if pos == n:
            return f
        if pos + 12 > n:
            return None
        nt = struct.unpack_from("<H", b, pos + 10)[0]
        if not (1 <= nt <= 64):
            return None
        q = pos + 12
        for _ in range(nt):
            if q + 2 > n:
                return None
            t = struct.unpack_from("<H", b, q)[0]
            if t not in TAGS:
                return None
            q += 2 + TAGS[t]
            if q > n:
                return None
        f += 1
        if q == n:
            return f
        if q + 4 > n:
            return None
        pos = q + 4


def walk_records(b, pos):
    n = len(b)
    r = 0
    while True:
        if pos + REC > n:
            return None
        q = pos + 36
        nt = struct.unpack_from("<H", b, q)[0]
        if not (1 <= nt <= 16):
            return None
        q += 2
        for _ in range(nt):
            if q + 2 > n:
                return None
            t = struct.unpack_from("<H", b, q)[0]
            if t not in TAGS:
                return None
            q += 2 + TAGS[t]
            if q > n:
                return None
        if q != pos + REC:
            return None
        r += 1
        pos = q
        if pos == n:
            return r
        if pos + MARK > n:
            return None
        pos += MARK


def main():
    os.makedirs(OUT, exist_ok=True)
    fs = glob.glob(os.path.join(ROOT, "**", "*.ani"), recursive=True)
    failing = []
    base_ok = 0
    for p in fs:
        b = open(p, "rb").read()
        h = header(b)
        if not h:
            continue
        hdr, ver = h
        cnt = struct.unpack_from("<H", b, hdr)[0]
        bs = hdr + 6 + cnt * 3
        if bs > len(b):
            continue
        if (walk_frames(b, bs) or walk_records(b, bs)):
            base_ok += 1
        else:
            failing.append((p, b, hdr, cnt))
    print(f"base model ok {base_ok:,}   failing {len(failing):,}")

    hits = collections.Counter()
    recovered = 0
    for p, b, hdr, cnt in failing:
        found = None
        for df in range(0, 65):
            bs = hdr + df
            if bs >= len(b):
                break
            if walk_frames(b, bs):
                found = ("frames", df, hdr)
                break
            if walk_records(b, bs):
                found = ("records", df, hdr)
                break
        if found:
            recovered += 1
            fam, df, hh = found
            hits[(fam, df - (6 + cnt * 3))] += 1
    print(f"recovered by rescanning the body start: {recovered:,} / {len(failing):,}")
    print("\n(family, delta from the assumed body start) -> files:")
    for (fam, d), c in hits.most_common(15):
        print(f"   {c:>6}  {fam:<8} delta={d:+d}")
    if not hits:
        print("   none")
    with open(os.path.join(OUT, "body_start_scan.json"), "w") as f:
        json.dump({"base_ok": base_ok, "failing": len(failing),
                   "recovered": recovered,
                   "hits": {f"{k[0]}|{k[1]:+d}": v for k, v in hits.most_common(30)}},
                  f, indent=1)


main()
