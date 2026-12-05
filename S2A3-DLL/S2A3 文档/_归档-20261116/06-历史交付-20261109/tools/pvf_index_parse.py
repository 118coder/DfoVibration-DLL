"""Parse the PVF index records and verify which fields are offset/size.

Record layout (uniform, verified over 216,655 transitions):
    u32 strlen; char path[strlen]; u32 f1; u32 f2; u32 f3; u32 f4
"""
from __future__ import annotations
import struct, sys, collections

IDX = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_decoded\index_decrypted.bin"
d = open(IDX, "rb").read()

recs = []
p = 4
while p + 4 <= len(d):
    ln = struct.unpack_from("<I", d, p)[0]
    if not (3 <= ln <= 300) or p + 4 + ln + 16 > len(d):
        break
    s = d[p + 4:p + 4 + ln]
    if not all(32 <= c < 127 for c in s):
        break
    f = struct.unpack_from("<4I", d, p + 4 + ln)
    recs.append((s.decode("ascii"), f))
    p += 4 + ln + 16

print(f"records: {len(recs):,}   consumed {p:,} / {len(d):,}  exact={p == len(d)}")
print(f"header u32 at 0: {struct.unpack_from('<I', d, 0)[0]:,}")

for i, (s, f) in enumerate(recs[:5]):
    print(f"  {s[:56]:<56} f1={f[0]:>9,} f2={f[1]:>#010x} f3={f[2]:>11,} f4={f[3]:>10,}")

PAYLOAD_START = 0x107D570
PAYLOAD_SIZE = 172171800 - PAYLOAD_START
print(f"\npayload: start={PAYLOAD_START:#x} size={PAYLOAD_SIZE:,}")

for label, oi, si in (("f3=off, f1=size", 2, 0), ("f3=off, f4=size", 2, 3),
                      ("f1=off, f4=size", 0, 3)):
    rs = sorted(recs, key=lambda r: r[1][oi])
    ok = True
    overlap = 0
    for i in range(len(rs) - 1):
        end = rs[i][1][oi] + rs[i][1][si]
        if end > rs[i + 1][1][oi]:
            overlap += 1
        if end > PAYLOAD_SIZE:
            ok = False
    cover = max(r[1][oi] + r[1][si] for r in rs)
    print(f"{label:16} overlaps={overlap:>6}  max_end={cover:>12,}  payload={PAYLOAD_SIZE:>12,}  fits={cover <= PAYLOAD_SIZE}")
