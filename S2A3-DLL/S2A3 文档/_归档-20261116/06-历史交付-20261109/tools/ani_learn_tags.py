"""Learn the remaining .ani tag sizes now that the frame model is solid.

Frame: u16 image; i32 x; i32 y; u16 nTags; tag*;  then u32 link (absent on the
last frame).  We require a full-file parse ending exactly on EOF, allow unknown
tags any payload size 0..64 while learning, and keep only sizes with strong
corpus support.
"""
from __future__ import annotations
import os, glob, struct, collections, json, sys

ROOT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_extract"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\ani_probe"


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
    return 8 + plen


def solve(b, start, known, want_votes=False, limit=200000):
    """DFS with memo over positions.  Returns (ok, votes) where votes=[(tag,size)]."""
    n = len(b)
    memo = {}
    steps = [0]

    def tags_end(q, k, acc):
        """End positions after k tags starting at q, plus sizes used."""
        if steps[0] > limit:
            return None
        if k == 0:
            return (q, list(acc))
        if q + 2 > n:
            return None
        t = struct.unpack_from("<H", b, q)[0]
        if t in known:
            return tags_end(q + 2 + known[t], k - 1, acc)
        # unknown: try every size, prefer small
        for s in range(0, 65):
            r = tags_end(q + 2 + s, k - 1, acc + [(t, s)])
            if r:
                return r
        return None

    def walk(pos, acc):
        if steps[0] > limit:
            return None
        if pos == n:
            return list(acc)
        if pos + 12 > n:
            return None
        nt = struct.unpack_from("<H", b, pos + 10)[0]
        if not (1 <= nt <= 64):
            return None
        r = tags_end(pos + 12, nt, [])
        if r is None:
            return None
        q, used = r
        if q == n:
            return list(acc + used)
        if q + 4 > n:
            return None
        got = walk(q + 4, acc + used)
        return got

    steps[0] += 1
    return walk(start, [])


def main():
    os.makedirs(OUT, exist_ok=True)
    fs = glob.glob(os.path.join(ROOT, "**", "*.ani"), recursive=True)
    print(f"files {len(fs):,}")
    known = {0x0C: 4}
    for it in range(6):
        votes = collections.defaultdict(collections.Counter)
        ok = 0
        for p in fs:
            b = open(p, "rb").read()
            h = header(b)
            if not h:
                continue
            r = solve(b, h, known)
            if r is None:
                continue
            ok += 1
            for t, s in r:
                if t not in known:
                    votes[t][s] += 1
        added = 0
        for t, ctr in votes.items():
            size, cnt = ctr.most_common(1)[0]
            total = sum(ctr.values())
            if cnt >= 200 and cnt / total >= 0.75:
                known[t] = size
                added += 1
        print(f"iter {it}: solved {ok:,}  learned +{added}  table={len(known)}")
        if not added:
            break
    print("\nfinal tag table:")
    for t, s in sorted(known.items()):
        print(f"   0x{t:04X} ({t:>5}) -> {s}")
    with open(os.path.join(OUT, "tag_table_learned.json"), "w") as f:
        json.dump({hex(k): v for k, v in known.items()}, f, indent=1)


main()
