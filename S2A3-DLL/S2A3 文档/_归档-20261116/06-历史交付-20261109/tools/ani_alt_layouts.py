"""Search for the frame layout used by the .ani files the current model misses.

The main model is
    u16 image; i32 x; i32 y; u16 nTags; tag*; u32 link
Those files instead show a run of i32 values followed by the same
`ntags/tag/payload` tail, so field order or widths must differ.

We test a family of layouts against every failing file and keep the one that
parses the most files exactly to EOF.
"""
from __future__ import annotations
import os, glob, struct, collections, json

ROOT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_extract"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\ani_probe"
TAGS = {0x07: 8, 0x08: 4, 0x09: 4, 0x0A: 1, 0x0B: 2, 0x0C: 4, 0x0D: 2, 0x17: 4}
MAXF = 2000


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


# frame readers: each takes (b, pos) and returns the position after the frame,
# or None.  `link` decides whether a u32 trailer is consumed.
def mk(order, widths, link):
    """order: sequence over {'i','x','y','n'}; widths: dict field->bytes."""
    total = sum(widths[f] for f in order)

    def read(b, pos):
        n = len(b)
        if pos + total > n:
            return None
        q = pos
        nt = None
        for f in order:
            w = widths[f]
            if f == "n":
                nt = struct.unpack_from("<H", b, q)[0]
            q += w
        if nt is None or not (1 <= nt <= 64):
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
        if q == n:
            return q
        if link:
            if q + 4 > n:
                return None
            return q + 4
        return q
    return read


LAYOUTS = {
    "A img16: i2 x4 y4 n2 + link": mk("ixyn", {"i": 2, "x": 4, "y": 4, "n": 2}, True),
    "B x4 y4 img16 n2 + link": mk("xyin", {"x": 4, "y": 4, "i": 2, "n": 2}, True),
    "C x2 y2 img16 n2 + link": mk("ixyn", {"i": 2, "x": 2, "y": 2, "n": 2}, True),
    "D x2 y2 img16 n2 (no link)": mk("ixyn", {"i": 2, "x": 2, "y": 2, "n": 2}, False),
    "E img16 x4 y4 n2 (no link)": mk("ixyn", {"i": 2, "x": 4, "y": 4, "n": 2}, False),
    "F x4 y4 img32 n2 + link": mk("xyin", {"x": 4, "y": 4, "i": 4, "n": 2}, True),
    "G img32 x4 y4 n2 + link": mk("ixyn", {"i": 4, "x": 4, "y": 4, "n": 2}, True),
}


def walk(b, start, reader):
    n = len(b)
    pos = start
    frames = 0
    while pos < n:
        q = reader(b, pos)
        if q is None or q <= pos:
            return None
        pos = q
        frames += 1
        if frames > MAXF:
            return None
    return frames if pos == n else None


def main():
    os.makedirs(OUT, exist_ok=True)
    fs = glob.glob(os.path.join(ROOT, "**", "*.ani"), recursive=True)
    failing = []
    ok_main = 0
    main_reader = mk("ixyn", {"i": 2, "x": 4, "y": 4, "n": 2}, True)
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
        if walk(b, bs, main_reader):
            ok_main += 1
        else:
            failing.append((p, b, hdr))
    print(f"main model ok {ok_main:,}   failing {len(failing):,}")

    results = collections.Counter()
    detail = collections.defaultdict(collections.Counter)
    for p, b, hdr in failing[:6000]:
        for d in (0, 2, 4, 6, 8, 10, 12):
            bs = hdr + d
            if bs >= len(b):
                continue
            for name, rd in LAYOUTS.items():
                if walk(b, bs, rd):
                    results[(name, d)] += 1
                    break
            else:
                continue
            break
    print("\nrecovered by layout (layout, body offset) -> files:")
    for (name, d), c in results.most_common(12):
        print(f"   {c:>5}  {name}   body=hdr+{d}")
    if not results:
        print("   none of the tested layouts parse these files")
    with open(os.path.join(OUT, "alt_layouts.json"), "w") as f:
        json.dump({"failing": len(failing),
                   "main_ok": ok_main,
                   "recovered": {f"{k[0]}|+{k[1]}": v for k, v in results.items()}}, f, indent=1)


main()
