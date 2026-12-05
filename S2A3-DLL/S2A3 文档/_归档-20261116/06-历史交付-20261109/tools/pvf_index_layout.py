"""Recover the PVF index record layout by scanning for path records.

For every plausible `u32 len; char path[len]` at any byte position we record the
end of the string and the distance to the next record start.  The distribution of
those gaps reveals how many trailing u32 fields a record has (and whether the
layout is uniform or tree-shaped).
"""
from __future__ import annotations
import struct, sys, collections, json, os

IDX = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_decoded\index_decrypted.bin"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_decoded"
d = open(IDX, "rb").read()
print("index size", len(d))

PATH_CHARS = set(range(32, 127))


def rec_at(p):
    """Return (strlen, string, end_of_string) if a path record starts at p."""
    if p + 4 > len(d):
        return None
    ln = struct.unpack_from("<I", d, p)[0]
    if not (3 <= ln <= 300) or p + 4 + ln > len(d):
        return None
    s = d[p + 4:p + 4 + ln]
    if not all(c in PATH_CHARS for c in s):
        return None
    try:
        t = s.decode("ascii")
    except UnicodeDecodeError:
        return None
    if not (t.endswith((".ani", ".equ", ".act", ".stk", ".atk", ".obj", ".key",
                        ".qst", ".ai", ".aic", ".ptl", ".til", ".anis", ".etc",
                        ".lst", ".img", ".txt", ".dat", ".ui", ".map")) or "/" in t):
        return None
    return ln, t, p + 4 + ln


# find the first record
first = None
for p in range(0, 64):
    r = rec_at(p)
    if r:
        first = p
        break
print("first record at", first, rec_at(first) if first is not None else None)

recs = []
p = first
while p is not None and p < len(d):
    r = rec_at(p)
    if not r:
        break
    ln, s, end = r
    recs.append((p, ln, s, end))
    # try to find the next record: the trailing field block is small, search a window
    nxt = None
    for gap in range(0, 64):
        q = end + gap
        if q >= len(d):
            break
        if rec_at(q):
            nxt = q
            break
    if nxt is None:
        break
    p = nxt

print(f"records parsed: {len(recs):,}")
gaps = collections.Counter(recs[i + 1][0] - recs[i][3] for i in range(len(recs) - 1))
print("gap histogram (bytes between end of string and next record):")
for g, n in gaps.most_common(10):
    print(f"   gap={g:>3}  count={n:,}")

# with the dominant gap, dump the trailing fields of the first records
dom = gaps.most_common(1)[0][0] if gaps else 0
print(f"\ndominant trailing field block = {dom} bytes")
for p, ln, s, end in recs[:8]:
    tail = d[end:end + dom]
    vals = struct.unpack_from("<%dI" % (dom // 4), tail, 0) if dom >= 4 else ()
    print(f"  {s[:58]:<58} tail={[hex(v) for v in vals]}")

with open(os.path.join(OUT, "records_scan.json"), "w") as f:
    json.dump([[p, ln, s] for p, ln, s, _ in recs[:5000]], f, indent=0)
