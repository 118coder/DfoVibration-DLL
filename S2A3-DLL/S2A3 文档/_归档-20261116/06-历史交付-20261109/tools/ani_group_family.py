"""Third .ani family: frames built from 26-byte `0x0E + 6*i32` groups.

Verified arithmetic (character/fighter/animation/attack2.ani):
    frame0 = 24-byte prologue + 6 groups + 20-byte tail      = 200
    frame1 = 2-byte count     + 3 groups + 20-byte tail      = 100
    26-byte group = u16 0x000E + 6 * i32
    20-byte tail  = u16 a, u16 b, i32 x, i32 y, u16 nTags, tag*
"""
import sys, os, glob, struct, collections

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import dnf.ani as A

ROOT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_extract"
TAGS = A.TAG_SIZES
GROUP = 26


def walk_groups(b, p):
    """groups until a non-0x0E, then the 20-byte tail with its tag block."""
    n = len(b)
    frames = 0
    while p < n:
        # leading byte(s): either a 2-byte count or a 24-byte prologue; skip by
        # requiring the next 0x0E group, else treat what follows as the tail.
        while p + 2 <= n and struct.unpack_from("<H", b, p)[0] == 0x000E:
            p += GROUP
            if p > n:
                return None
        if p + 20 > n:
            return None
        q = p + 4 + 4 + 4 + 2          # a(2) b(2) x(4) y(4) ntags(2) -> 14
        nt = struct.unpack_from("<H", b, p + 12)[0]
        q = p + 14
        if not (1 <= nt <= 16):
            return None
        for _ in range(nt):
            if q + 2 > n:
                return None
            t = struct.unpack_from("<H", b, q)[0]
            if t not in TAGS:
                return None
            q += 2 + TAGS[t]
            if q > n:
                return None
        frames += 1
        p = q
        if frames > 4000:
            return None
    return frames if p == n else None


def main():
    fs = glob.glob(os.path.join(ROOT, "**", "*.ani"), recursive=True)
    print(f"files {len(fs):,}")
    base = new = 0
    starts = collections.Counter()
    for p in fs:
        b = open(p, "rb").read()
        h = A._header(b)
        if not h:
            continue
        ver, path, hdr, cnt = h
        a = A.parse(b)
        ok_base = bool(a and a.consumed == len(b) and (a.frames or a.records))
        if ok_base:
            base += 1
            continue
        bs = hdr + 6 + cnt * 3
        for d in range(0, 41):
            s = bs + d
            if s >= len(b):
                break
            r = walk_groups(b, s)
            if r:
                new += 1
                starts[d] += 1
                break
    print(f"existing model ok : {base:,}")
    print(f"third family adds : {new:,}")
    print(f"starts (delta): {dict(starts.most_common(8))}")
    tot = base + new
    print(f"total {tot:,} / {len(fs):,} = {100*tot/len(fs):.1f}%")


main()
