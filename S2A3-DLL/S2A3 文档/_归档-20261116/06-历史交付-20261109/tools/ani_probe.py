"""Reverse the .ani (animation) binary format statistically.

Known so far:  u16 version; u16 pad; u32 pathLen; char path[pathLen]; then frames.
This script parses the header of every .ani, then looks for a (count, recordSize)
pair that explains the remaining bytes, across the whole corpus.
"""
from __future__ import annotations
import os, glob, struct, collections, json, sys

ROOT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_extract"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\ani_probe"


def parse_header(b):
    if len(b) < 8:
        return None
    ver, pad = struct.unpack_from("<HH", b, 0)
    if ver > 0x40 or pad > 8:
        return None
    plen = struct.unpack_from("<I", b, 4)[0]
    if not (3 <= plen <= 400) or 8 + plen > len(b):
        return None
    path = b[8:8 + plen]
    if not all(32 <= c < 127 for c in path):
        return None
    return {"ver": ver, "pad": pad, "plen": plen,
            "path": path.decode("ascii"), "hdr": 8 + plen}


def main():
    os.makedirs(OUT, exist_ok=True)
    files = glob.glob(os.path.join(ROOT, "**", "*.ani"), recursive=True)
    print(f".ani files: {len(files):,}")

    versions = collections.Counter()
    rest_lens = collections.Counter()
    mod_hits = collections.Counter()
    counts = collections.Counter()
    bad = 0
    samples = collections.defaultdict(list)

    for p in files:
        try:
            b = open(p, "rb").read()
        except OSError:
            bad += 1
            continue
        h = parse_header(b)
        if not h:
            bad += 1
            continue
        versions[h["ver"]] += 1
        rest = b[h["hdr"]:]
        rest_lens[len(rest)] += 1
        if len(samples[h["ver"]]) < 3:
            samples[h["ver"]].append((os.path.relpath(p, ROOT), b, h))
        # which record sizes divide the remainder evenly?
        for rs in range(2, 41, 2):
            q, r = divmod(len(rest), rs)
            if r == 0 and q:
                mod_hits[rs] += 1
        # look for a small count near the start of the frame area
        if len(rest) >= 12:
            for off in range(0, 12, 2):
                for w, tag in ((2, "u16"), (4, "u32")):
                    if off + w <= len(rest):
                        v = int.from_bytes(rest[off:off + w], "little")
                        if v:
                            counts[(off, w, tag)] += 1

    if files:
        print(f"header parsed: {len(files)-bad:,}  failed: {bad:,}")
    print("versions:", dict(versions))
    print("\nrecord-size candidates (%=files whose remainder divides evenly):")
    n = max(1, len(files) - bad)
    for rs, c in mod_hits.most_common(10):
        print(f"   size {rs:>3}: {c:>7,}  ({100*c/n:5.1f}%)")
    print("\nframe-area length distribution (top 10):")
    for L, c in rest_lens.most_common(10):
        print(f"   {L:>6} bytes: {c:>7,}")

    with open(os.path.join(OUT, "stats.json"), "w") as f:
        json.dump({"versions": dict(versions),
                   "record_size_hits": dict(mod_hits),
                   "rest_len_top": rest_lens.most_common(40),
                   "files": len(files), "failed": bad}, f, indent=1)

    # dump one sample per version for eyeballing
    for ver, items in sorted(samples.items()):
        for rel, b, h in items[:1]:
            with open(os.path.join(OUT, f"sample_v{ver}.bin"), "wb") as f:
                f.write(b)
            print(f"\n--- sample v{ver}: {rel} ({len(b)} B) ---")
            rest = b[h["hdr"]:]
            for off in range(0, min(len(rest), 96), 16):
                seg = rest[off:off + 16]
                print(f"   +{off:03x}  {seg.hex(' ')}")


main()
