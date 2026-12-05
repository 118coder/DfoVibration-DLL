"""Test structural hypotheses for the .ani frame/tag stream.

Hypothesis A: TLV - u16 tag, u16 len, payload[len]
Hypothesis B: frame = u16 index, int32 x, int32 y, u16 ntags, then tags
              with u16 tag + payload whose size is tag-dependent.

A parser "passes" when it consumes the frame area exactly to EOF.
"""
from __future__ import annotations
import os, glob, struct, collections, sys

ROOT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_extract"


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
    return 8 + plen


def try_tlv(b, p):
    """u16 tag, u16 len, payload -- must land exactly on EOF."""
    n, tags = 0, []
    while p < len(b):
        if p + 4 > len(b):
            return None
        tag, ln = struct.unpack_from("<HH", b, p)
        p += 4
        if ln > len(b) - p:
            return None
        tags.append((tag, ln))
        p += ln
        n += 1
        if n > 10000:
            return None
    return tags


def try_frames(b, p):
    """u16 idx, int32 x, int32 y, u16 ntags  (then unknown tag encodings)."""
    frames = []
    while p < len(b):
        if p + 12 > len(b):
            return None
        idx = struct.unpack_from("<H", b, p)[0]
        x, y = struct.unpack_from("<ii", b, p + 2)
        nt = struct.unpack_from("<H", b, p + 10)[0]
        frames.append((idx, x, y, nt))
        p += 12
        if len(frames) > 5000:
            return None
        break        # only the first frame header is checked here
    return frames


def main():
    files = glob.glob(os.path.join(ROOT, "**", "*.ani"), recursive=True)
    print(f".ani files: {len(files):,}")
    ok_tlv = 0
    tlv_tags = collections.Counter()
    frame_ok = 0
    idx_seq = 0
    checked = 0
    for p in files[:20000]:
        b = open(p, "rb").read()
        h = header(b)
        if not h:
            continue
        checked += 1
        rest = b[h:]
        tags = try_tlv(rest, 0)
        if tags is not None:
            ok_tlv += 1
            for t, l in tags:
                tlv_tags[(t, l)] += 1
        f = try_frames(rest, 0)
        if f:
            frame_ok += 1
            if f[0][0] == 0:
                idx_seq += 1
    print(f"checked: {checked:,}")
    print(f"  TLV (u16 tag,u16 len,payload) consumes to EOF: {ok_tlv:,} "
          f"({100*ok_tlv/max(1,checked):.1f}%)")
    print(f"  frame header plausible (idx=0 first): {idx_seq:,} "
          f"({100*idx_seq/max(1,checked):.1f}%)")
    print("  most common (tag,len) pairs:")
    for (t, l), c in tlv_tags.most_common(16):
        print(f"     tag={t:<5} len={l:<5} x{c:,}")


main()
