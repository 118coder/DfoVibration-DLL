"""Find the real element size of the .ani `extra` array.

Body starts after: u16 count, u16, u16, then count elements.  We assumed 3-byte
elements.  Files that still fail may use a different element size, possibly per
version.  For each failing file we search E in 0..8 and record which one lets the
file parse with the learned tag table.
"""
from __future__ import annotations
import os, glob, struct, collections, json, sys

ROOT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_extract"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\ani_probe"

TAGS = {0x07: 8, 0x08: 4, 0x09: 4, 0x0A: 1, 0x0B: 2, 0x0C: 4, 0x0D: 2, 0x17: 4}
MAX_FRAMES = 4000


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


def walk(b, pos, sizes):
    n = len(b)
    frames = 0
    while True:
        if pos == n:
            return frames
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
            if t not in sizes:
                return None
            q += 2 + sizes[t]
            if q > n:
                return None
        frames += 1
        if frames > MAX_FRAMES:
            return None
        if q == n:
            return frames
        if q + 4 > n:
            return None
        pos = q + 4


def main():
    os.makedirs(OUT, exist_ok=True)
    fs = glob.glob(os.path.join(ROOT, "**", "*.ani"), recursive=True)
    print(f"files {len(fs):,}")
    by_ver = collections.defaultdict(collections.Counter)
    hdr_fail = 0
    none_ok = 0
    cur_ok = 0
    for p in fs:
        b = open(p, "rb").read()
        h = header(b)
        if not h:
            hdr_fail += 1
            continue
        hdr, ver = h
        # current model
        cnt = struct.unpack_from("<H", b, hdr)[0]
        bs = hdr + 6 + cnt * 3
        if bs <= len(b) and walk(b, bs, TAGS):
            cur_ok += 1
            by_ver[ver][3] += 1
            continue
        found = None
        for E in range(0, 9):
            if E == 3:
                continue
            bs = hdr + 6 + cnt * E
            if bs > len(b):
                continue
            if walk(b, bs, TAGS):
                found = E
                break
        if found is None:
            none_ok += 1
        else:
            by_ver[ver][found] += 1

    print(f"header fail {hdr_fail:,}   parse with E=3 (current) {cur_ok:,}   "
          f"recoverable with other E {sum(v for k, c in by_ver.items() for k2, v in c.items() if k2 != 3):,}   "
          f"unexplained {none_ok:,}")
    print("\nversion -> element size distribution (top 3):")
    for ver in sorted(by_ver)[:40]:
        tot = sum(by_ver[ver].values())
        print(f"   v{ver:<3} n={tot:<6} {by_ver[ver].most_common(3)}")

    tot_by_E = collections.Counter()
    for ver, c in by_ver.items():
        for E, n in c.items():
            tot_by_E[E] += n
    print("\noverall element size:", dict(tot_by_E.most_common()))
    with open(os.path.join(OUT, "extra_elem.json"), "w") as f:
        json.dump({"by_version": {str(k): dict(v) for k, v in by_ver.items()},
                   "overall": dict(tot_by_E), "header_fail": hdr_fail,
                   "unexplained": none_ok}, f, indent=1)


main()
