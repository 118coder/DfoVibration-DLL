"""Confirm the .ani frame model and measure the prefix before the first frame.

Model under test
    u16 version; u16 pad; u32 pathLen; char path[pathLen]
    <prefix, variable length>
    frames:  u16 imageIndex; i32 offX; i32 offY; u16 nTags; (u16 tag, payload)*
             payload length is tag-dependent; 0x0C is known to be 4 bytes.

A file "parses" when the frame chain lands exactly on EOF.  The prefix length is
the one that makes the most files parse.
"""
from __future__ import annotations
import os, glob, struct, collections, json

ROOT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_extract"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\ani_probe"
MAX_FRAMES = 3000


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
        pos = q


def main():
    os.makedirs(OUT, exist_ok=True)
    fs = sorted(glob.glob(os.path.join(ROOT, "**", "*.ani"), recursive=True),
                key=os.path.getsize)
    sample = fs[:20000]
    sizes = {0x0C: 4}
    hits = collections.Counter()
    ok_files = 0
    frames_hist = collections.Counter()
    for p in sample:
        b = open(p, "rb").read()
        h = header(b)
        if not h:
            continue
        hdr, ver = h
        for d in range(0, 33):
            r = walk(b, hdr + d, sizes)
            if r is not None:
                hits[d] += 1
                ok_files += 1
                frames_hist[r] += 1
                break
    print(f"sample {len(sample):,}  parsed {ok_files:,}")
    print("prefix length -> files:", dict(hits.most_common(12)))
    print("frames per file:", dict(frames_hist.most_common(10)))
    with open(os.path.join(OUT, "prefix_scan.json"), "w") as f:
        json.dump({"prefix": dict(hits), "frames": dict(frames_hist),
                   "parsed": ok_files, "sample": len(sample)}, f, indent=1)


main()
