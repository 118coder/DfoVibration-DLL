"""Solve .ani with a DP that tolerates unknown tags.

For a given start offset we ask: does *some* choice of payload sizes (0..64) let
the frame chain land exactly on EOF?  If yes the file is explained, and the
sizes used along the path become votes for the tag table.  The correct prefix
length is the one that explains the most files.
"""
from __future__ import annotations
import os, glob, struct, collections, json, sys

ROOT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_extract"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\ani_probe"
MAXSIZE = 64
MAX_FRAMES = 4000


def header(b):
    if len(b) < 8:
        return None
    ver, pad = struct.unpack_from("<HH", b, 0)
    if ver > 0x40 or pad > 8:
        return None
    plen = struct.unpack_from("<I", b, 4)[0]
    if not (3 <= plen <= 400) or 8 + plen > len(b):
        return None
    if not all(32 <= c < 127 for c in b[8:8 + plen]):
        return None
    return 8 + plen, ver


def solve(b, start, known, budget=200000):
    """Return a list of (tag,size) votes for one successful path, or None.

    DP over (position in tag list) with memo; prefers sizes already in `known`.
    """
    n = len(b)
    # frame_pos -> list of (tag,size) or None
    seen = {}
    steps = [0]

    def tags_ends(q, k):
        """All end positions after consuming k tags from q, with the sizes used."""
        # memo on (q,k)
        key = (q, k)
        if key in seen:
            return seen[key]
        if steps[0] > budget:
            seen[key] = []
            return []
        res = []
        if k == 0:
            res = [(q, ())]
        elif q + 2 > n:
            res = []
        else:
            t = struct.unpack_from("<H", b, q)[0]
            order = list(range(0, MAXSIZE + 1))
            if t in known:                      # try the known size first
                order.remove(known[t]); order.insert(0, known[t])
            for s in order:
                r = q + 2 + s
                if r > n:
                    break
                for end, used in tags_ends(r, k - 1):
                    res.append((end, ((t, s),) + used))
                    if len(res) > 64:
                        break
                if len(res) > 64:
                    break
        steps[0] += 1
        seen[key] = res
        return res

    def from_pos(pos, frames):
        if pos == n:
            return ()
        if pos + 12 > n or frames > MAX_FRAMES:
            return None
        nt = struct.unpack_from("<H", b, pos + 10)[0]
        if not (1 <= nt <= 64):
            return None
        for end, used in tags_ends(pos + 12, nt):
            r = from_pos(end, frames + 1)
            if r is not None:
                return tuple(used) + r
        return None

    return from_pos(start, 0)


def main():
    os.makedirs(OUT, exist_ok=True)
    files = sorted(glob.glob(os.path.join(ROOT, "**", "*.ani"), recursive=True))
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else len(files)
    sample = files[:limit]
    print(f"files considered: {len(sample):,}")

    known = {}
    prefix = collections.defaultdict(collections.Counter)
    votes = collections.defaultdict(collections.Counter)
    ok_by_delta = collections.Counter()
    explained = 0

    for i, p in enumerate(sample):
        b = open(p, "rb").read()
        h = header(b)
        if not h:
            continue
        hdr, ver = h
        best = None
        for d in range(0, 17, 2):
            path = solve(b, hdr + d, known)
            if path is not None:
                best = (d, path)
                break
        if best is None:
            continue
        d, path = best
        explained += 1
        ok_by_delta[d] += 1
        prefix[ver][d] += 1
        for t, s in path:
            votes[t][s] += 1
        if (i + 1) % 2000 == 0:
            print(f"  {i+1:,} scanned, explained {explained:,}")

    print(f"\nexplained: {explained:,} / {len(sample):,}")
    print("prefix by delta:", dict(ok_by_delta.most_common(9)))
    print("\nper-version prefix:")
    for ver in sorted(prefix):
        print(f"   v{ver:<3} {prefix[ver].most_common(3)}")

    table = {}
    print("\ntag sizes (votes):")
    for t, ctr in sorted(votes.items(), key=lambda kv: -sum(kv[1].values())):
        size, n = ctr.most_common(1)[0]
        total = sum(ctr.values())
        if total >= 3:
            table[t] = size
            print(f"   tag {t:#06x} ({t:>5})  size {size:<3}  "
                  f"n={total:<6} agree {100*n/total:5.1f}%")

    with open(os.path.join(OUT, "dp_solve.json"), "w") as f:
        json.dump({"table": {hex(k): v for k, v in table.items()},
                   "prefix": {str(k): v.most_common() for k, v in prefix.items()},
                   "explained": explained, "sample": len(sample)}, f, indent=1)


main()
