"""Learn .ani tag payload sizes by measuring single-tag frames.

Frame layout (established):  u16 index; int32 offX; int32 offY; u16 nTags
For a frame with nTags == 1 the distance to the next frame header is
2 + payloadSize, so payloadSize is measured directly.
"""
from __future__ import annotations
import os, glob, struct, collections, json

ROOT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_extract"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\ani_probe"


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


def frame0_delta(b, p):
    for d in range(0, 9):
        q = p + d
        if q + 12 > len(b):
            break
        if struct.unpack_from("<H", b, q)[0] == 0 and 1 <= struct.unpack_from("<H", b, q + 10)[0] <= 64:
            return d
    return None


def next_frame(b, start, want_idx, window=260):
    """Find a plausible frame header for `want_idx` at or after `start`."""
    end = min(len(b) - 12, start + window)
    for q in range(start, end + 1):
        if struct.unpack_from("<H", b, q)[0] != want_idx:
            continue
        nt = struct.unpack_from("<H", b, q + 10)[0]
        if 1 <= nt <= 64:
            return q
    return None


def main():
    os.makedirs(OUT, exist_ok=True)
    files = glob.glob(os.path.join(ROOT, "**", "*.ani"), recursive=True)
    single = collections.defaultdict(collections.Counter)   # tag -> size counter
    ntags_hist = collections.Counter()
    usable = 0
    frames = 0
    for p in files[:30000]:
        b = open(p, "rb").read()
        h = header(b)
        if not h:
            continue
        d = frame0_delta(b, h)
        if d is None:
            continue
        usable += 1
        pos = h + d
        guard = 0
        while pos + 12 <= len(b) and guard < 3000:
            guard += 1
            idx = struct.unpack_from("<H", b, pos)[0]
            nt = struct.unpack_from("<H", b, pos + 10)[0]
            if not (1 <= nt <= 64):
                break
            ntags_hist[nt] += 1
            frames += 1
            nxt = next_frame(b, pos + 12, idx + 1)
            if nxt is None:
                # maybe the last frame: must end at EOF
                break
            gap = nxt - (pos + 12)
            if nt == 1:
                tag = struct.unpack_from("<H", b, pos + 12)[0]
                single[tag][gap - 2] += 1
            pos = nxt

    print(f"usable files {usable:,}  frames walked {frames:,}")
    print("nTags histogram:", dict(ntags_hist.most_common(10)))
    print("\nmeasured payload size per tag (single-tag frames):")
    table = {}
    for tag, ctr in sorted(single.items()):
        size, n = ctr.most_common(1)[0]
        total = sum(ctr.values())
        agree = 100 * n / total
        table[tag] = {"size": size, "n": total, "agree": round(agree, 1)}
        print(f"   tag {tag:#06x} ({tag:>5})  size {size:>3}  n={total:<6} agreement {agree:5.1f}%"
              + ("   <-- inconsistent" if agree < 90 else ""))
    with open(os.path.join(OUT, "tag_sizes.json"), "w") as f:
        json.dump(table, f, indent=1)


main()
