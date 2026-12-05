"""Test the CNAnimation::Load model against real .ani files.

Model (from nengine 0x10004EF0):
    u16 layerCount
    per layer:  u16 keyFrameCount; then keyFrameCount * 40 bytes

Find the start offset that makes the parse land exactly on EOF.
"""
from __future__ import annotations
import os, glob, struct, collections

ROOT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_extract"
KF = 40


def parse(b, p):
    if p + 2 > len(b):
        return None
    layers = struct.unpack_from("<H", b, p)[0]
    p += 2
    if layers > 64:
        return None
    total = 0
    for _ in range(layers):
        if p + 2 > len(b):
            return None
        kf = struct.unpack_from("<H", b, p)[0]
        p += 2
        if kf > 4096:
            return None
        p += kf * KF
        if p > len(b):
            return None
        total += kf
    return p, layers, total


def main():
    files = sorted(glob.glob(os.path.join(ROOT, "**", "*.ani"), recursive=True))
    print(f"files: {len(files):,}")
    starts = collections.Counter()
    ok = 0
    checked = 0
    layer_hist = collections.Counter()
    for path in files[:4000]:
        b = open(path, "rb").read()
        checked += 1
        found = None
        for d in range(0, min(300, len(b))):
            r = parse(b, d)
            if r and r[0] == len(b):
                found = (d, r[1], r[2])
                break
        if found:
            ok += 1
            starts[found[0]] += 1
            layer_hist[found[1]] += 1
    print(f"checked {checked:,}  matched exactly to EOF: {ok:,}")
    print("start offset distribution:", dict(starts.most_common(10)))
    print("layer count distribution:", dict(layer_hist.most_common(10)))


main()
