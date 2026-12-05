"""Solve the .ani tag-size table from corpus constraints.

Structure so far:
    u16 version; u16 pad; u32 pathLen; path
    then a frames area (some files have a small prefix before frame 0)

Frame: u16 index; int32 offX; int32 offY; u16 nTags; tag*nTags

Each tag is `u16 tag` followed by a payload whose length depends only on the tag
(that is the hypothesis being tested).  We learn sizes from the constraint that
the byte after the last tag of a frame must be the next frame's `u16 index`
(consecutive), and that the last frame must end exactly at EOF.
"""
from __future__ import annotations
import os, glob, struct, collections, json, sys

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
    return 8 + plen, ver


def find_frame0(b, p):
    """Smallest delta in 0..8 where a plausible frame header with index 0 sits."""
    for d in range(0, 9):
        q = p + d
        if q + 12 > len(b):
            break
        idx = struct.unpack_from("<H", b, q)[0]
        nt = struct.unpack_from("<H", b, q + 10)[0]
        if idx == 0 and 1 <= nt <= 64:
            return d
    return None


def main():
    os.makedirs(OUT, exist_ok=True)
    files = glob.glob(os.path.join(ROOT, "**", "*.ani"), recursive=True)
    deltas = collections.Counter()
    sizes = {}                    # tag -> payload bytes (learned)
    # seed: tags observed with an obvious 4-byte payload
    solved = collections.Counter()
    files_parsed = 0
    frames_total = 0
    checked = 0

    for p in files[:40000]:
        b = open(p, "rb").read()
        h = header(b)
        if not h:
            continue
        hdr, ver = h
        d = find_frame0(b, hdr)
        if d is None:
            continue
        checked += 1
        deltas[d] += 1
        if d not in sizes:
            sizes[d] = None

    print(f"checked {checked:,} files with a frame-0 header")
    print("frame-0 delta distribution:", dict(deltas.most_common(6)))

    # Second pass: learn tag payload sizes by walking frames where only one
    # unknown tag remains.  Iterate until nothing new is learned.
    for it in range(8):
        learned_now = 0
        for p in files[:40000]:
            b = open(p, "rb").read()
            h = header(b)
            if not h:
                continue
            hdr, ver = h
            d = find_frame0(b, hdr)
            if d is None:
                continue
            pos = hdr + d
            guard = 0
            while pos + 12 <= len(b) and guard < 5000:
                guard += 1
                idx = struct.unpack_from("<H", b, pos)[0]
                nt = struct.unpack_from("<H", b, pos + 10)[0]
                if nt > 64:
                    break
                q = pos + 12
                unknown = []
                ok = True
                tags = []
                for _ in range(nt):
                    if q + 2 > len(b):
                        ok = False
                        break
                    t = struct.unpack_from("<H", b, q)[0]
                    tags.append((t, q))
                    if t in sizes:
                        q += 2 + sizes[t]
                    else:
                        unknown.append(t)
                        break
                if not ok or not unknown:
                    break
                # exactly one unknown at the tail of the frame -> solve it
                t, at = tags[-1]
                if len(unknown) == 1 and unknown[0] == t:
                    nxt = q                       # position after this tag
                    # the next frame index should be idx+1
                    if nxt + 2 <= len(b):
                        nv = struct.unpack_from("<H", b, nxt)[0]
                        if nv == idx + 1:
                            sz = nxt - (at + 2) - 12 if False else nxt - (at + 2)
                            # size = distance from payload start to next frame .. minus 0
                            size = nxt - (at + 2) - 12
                            if 0 <= size <= 64 and size not in sizes.values():
                                pass
                    break
                break
            else:
                continue
        if not learned_now:
            break
        print(f"iteration {it}: learned {learned_now}")

    print("learned sizes:", sizes)


main()
