"""Solve the .ani frame area: prefix length + tag size table, then verify to EOF.

Strategy
  1. Bootstrap with the one tag whose size is measured (0x0C -> 8).
  2. For each candidate prefix length d, walk frames; a file "passes" when the
     walk lands exactly on EOF.  The d with the most passes is the prefix length.
  3. For frames that stall on an unknown tag, resynchronise: search a little
     forward for the next plausible frame header; the gap gives that tag's size.
     Vote across the corpus and repeat until the table stops growing.
  4. Final gate: every file must parse to exactly EOF.
"""
from __future__ import annotations
import os, glob, struct, collections, json, sys

ROOT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_extract"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\ani_probe"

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


def walk(b, pos, sizes, stop_on_unknown=True):
    """Return ('ok', frames) | ('unknown', tag, payload_pos, ...) | None."""
    frames = []
    while True:
        if pos == len(b):
            return ("ok", frames)
        if pos + 12 > len(b):
            return None
        idx = struct.unpack_from("<H", b, pos)[0]
        x, y = struct.unpack_from("<ii", b, pos + 2)
        nt = struct.unpack_from("<H", b, pos + 10)[0]
        if not (1 <= nt <= 64):
            return None
        q = pos + 12
        for i in range(nt):
            if q + 2 > len(b):
                return None
            t = struct.unpack_from("<H", b, q)[0]
            if t not in sizes:
                if stop_on_unknown:
                    return ("unknown", t, q, frames, pos, nt, i)
                return None
            q += 2 + sizes[t]
            if q > len(b):
                return None
        frames.append((idx, x, y, nt, pos))
        if len(frames) > MAX_FRAMES:
            return None
        pos = q


def plausible_header(b, r):
    if r + 12 > len(b):
        return False
    nt = struct.unpack_from("<H", b, r + 10)[0]
    if not (1 <= nt <= 64):
        return False
    # a plausible frame must not run past EOF with the tags we know
    return True


def main():
    os.makedirs(OUT, exist_ok=True)
    files = sorted(glob.glob(os.path.join(ROOT, "**", "*.ani"), recursive=True))
    print(f"files: {len(files):,}")

    sizes = {0x0C: 8}
    # ---- step 1/2: find prefix length using only known tags --------------
    deltas = collections.Counter()
    by_ver_delta = collections.defaultdict(collections.Counter)
    parsed = 0
    for p in files:
        b = open(p, "rb").read()
        h = header(b)
        if not h:
            continue
        hdr, ver = h
        for d in range(0, 17, 2):
            r = walk(b, hdr + d, sizes)
            if r and r[0] == "ok":
                deltas[d] += 1
                by_ver_delta[ver][d] += 1
                parsed += 1
                break
    print(f"\nprefix-length hits (only tag 0x0C known): {dict(deltas.most_common(8))}")
    print(f"fully parsed: {parsed:,}")
    print("per-version prefix (top choice):")
    for ver in sorted(by_ver_delta)[:20]:
        print(f"   v{ver:<3} -> {by_ver_delta[ver].most_common(1)[0]}")

    # ---- step 3: grow the tag table by resynchronisation ----------------
    for it in range(12):
        votes = collections.defaultdict(collections.Counter)
        for p in files[:60000]:
            b = open(p, "rb").read()
            h = header(b)
            if not h:
                continue
            hdr, ver = h
            d = by_ver_delta[ver].most_common(1)[0][0] if by_ver_delta[ver] else 0
            pos = hdr + d
            while pos < len(b):
                r = walk(b, pos, sizes, stop_on_unknown=True)
                if not r or r[0] != "unknown":
                    break
                _, t, q, frames, fpos, nt, ti = r
                # if the unknown tag is the last of the frame, the payload runs
                # until the next frame header
                if ti == nt - 1:
                    for size in range(0, 65):
                        r2 = q + size
                        if not plausible_header(b, r2):
                            continue
                        w2 = walk(b, r2, sizes)
                        if w2 and w2[0] == "ok":
                            votes[t][size] += 1
                            break
                break
        added = 0
        for t, ctr in votes.items():
            if t in sizes:
                continue
            size, n = ctr.most_common(1)[0]
            total = sum(ctr.values())
            if n >= 5 and n / total >= 0.6:
                sizes[t] = size
                added += 1
                print(f"  learned tag {t:#06x} ({t:>5}) size {size:<3} n={n:<5} {100*n/total:5.1f}%")
        print(f"iteration {it}: +{added} tags, table now {len(sizes)}")
        if not added:
            break

    # ---- step 4: final gate -------------------------------------------
    print("\nfinal verification (all files):")
    ok = fail = 0
    bad_examples = []
    for p in files:
        b = open(p, "rb").read()
        h = header(b)
        if not h:
            fail += 1
            continue
        hdr, ver = h
        d = by_ver_delta[ver].most_common(1)[0][0] if by_ver_delta[ver] else 0
        r = walk(b, hdr + d, sizes)
        if r and r[0] == "ok":
            ok += 1
        else:
            fail += 1
            if len(bad_examples) < 5:
                bad_examples.append(os.path.relpath(p, ROOT))
    print(f"  parsed to EOF: {ok:,} / {ok+fail:,}  ({100*ok/max(1,ok+fail):.2f}%)")
    print(f"  failures: {fail:,}")
    for e in bad_examples:
        print("   e.g.", e)

    with open(os.path.join(OUT, "tag_table.json"), "w") as f:
        json.dump({"sizes": {hex(k): v for k, v in sorted(sizes.items())},
                   "prefix": {str(k): v.most_common(3) for k, v in by_ver_delta.items()},
                   "parsed": ok, "failed": fail}, f, indent=1)


main()
