"""Incremental tag-size discovery for .ani.

The all-at-once DFS is exponential.  Instead we converge one tag at a time:

  1. Walk every file with the currently known tag table and note the *first*
     tag that blocks it.
  2. Group files by that blocking tag; for the biggest group, try every payload
     size 0..64 and keep the one that lets the most files parse to EOF.
  3. Add it to the table and repeat.

Each round costs (files in that group) x 65 walks, which stays bounded.
"""
from __future__ import annotations
import os, glob, struct, collections, json, sys

ROOT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_extract"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\ani_probe"
MAX_TEST = 900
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
    return 8 + plen


def body_start(b, h):
    """Skip the `u16 count + u16 + u16 + count*3` block after the path."""
    if h + 6 > len(b):
        return None
    count = struct.unpack_from("<H", b, h)[0]
    p = h + 6 + count * 3
    return p if p <= len(b) else None


def walk(b, pos, sizes):
    """Return ('ok', nframes) or ('blocked', tag) or None."""
    n = len(b)
    frames = 0
    while True:
        if pos == n:
            return ("ok", frames) if frames else ("ok_empty", frames)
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
                return ("blocked", t)
            q += 2 + sizes[t]
            if q > n:
                return None
        frames += 1
        if frames > MAX_FRAMES:
            return None
        if q == n:
            return ("ok", frames)
        if q + 4 > n:
            return None
        pos = q + 4


def main():
    os.makedirs(OUT, exist_ok=True)
    fs = glob.glob(os.path.join(ROOT, "**", "*.ani"), recursive=True)
    files = []
    for p in fs:
        try:
            files.append((p, open(p, "rb").read()))
        except OSError:
            pass
    print(f"loaded {len(files):,} files")

    known = {0x0C: 4}

    def counts(sizes, subset=None):
        ok = blk = other = 0
        blocked = collections.Counter()
        for p, b in (subset if subset is not None else files):
            h = header(b)
            if not h:
                other += 1
                continue
            bs = body_start(b, h)
            if bs is None:
                other += 1
                continue
            r = walk(b, bs, sizes)
            if r is None or r[0] == "ok_empty":
                other += 1
            elif r[0] == "ok":
                ok += 1
            else:
                blk += 1
                blocked[r[1]] += 1
        return ok, blk, other, blocked

    for it in range(30):
        ok, blk, other, blocked = counts(known)
        print(f"\niter {it}: ok={ok:,} blocked={blk:,} other={other:,} known={len(known)}")
        if not blocked:
            break
        # candidates: most common blocking tags
        cands = [t for t, c in blocked.most_common(10)]
        best = None
        for t in cands:
            group = []
            for p, b in files:
                h = header(b)
                if not h:
                    continue
                bs = body_start(b, h)
                if bs is None:
                    continue
                r = walk(b, bs, known)
                if r and r[0] == "blocked" and r[1] == t:
                    group.append((p, b))
                if len(group) >= MAX_TEST:
                    break
            if len(group) < 30:
                continue
            for s in range(0, 65):
                trial = dict(known)
                trial[t] = s
                good = 0
                for p, b in group:
                    h = header(b)
                    bs = body_start(b, h)
                    r = walk(b, bs, trial)
                    if r and r[0] == "ok":
                        good += 1
                if best is None or good > best[0]:
                    best = (good, t, s, len(group))
            print(f"   tag 0x{t:04X} group={len(group):,} best so far={best}")
        if not best or best[0] < 0.45 * best[3]:
            print("   no confident pick, stopping")
            break
        good, t, s, gsize = best
        known[t] = s
        print(f"   + tag 0x{t:04X} -> {s} bytes  ({good:,}/{gsize:,} files parse)")

    ok, blk, other, blocked = counts(known)
    print(f"\nfinal: ok={ok:,}  blocked={blk:,}  other={other:,}  tags={len(known)}")
    print("table:", {hex(k): v for k, v in sorted(known.items())})
    with open(os.path.join(OUT, "tag_table_incremental.json"), "w") as f:
        json.dump({"table": {hex(k): v for k, v in sorted(known.items())},
                   "ok": ok, "blocked": blk, "other": other,
                   "top_blockers": blocked.most_common(10)}, f, indent=1)


main()

