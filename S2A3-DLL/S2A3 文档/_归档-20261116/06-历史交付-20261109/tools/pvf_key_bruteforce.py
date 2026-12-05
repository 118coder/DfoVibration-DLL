"""Recover the PVF index keystream constant by structural brute force.

Cipher (from 0xe691c0): P = ROL32(C, 6) XOR K  (per 32-bit word).
K = (caller seed) XOR [0x1abb1ac], so K is unknown but constant for the buffer.

For each candidate first plaintext word P0 we get K = ROL(C0,6) ^ P0; then score
the whole page by how much of it looks like a decoded tree (small ints, ASCII).
"""
import os, struct, sys

PVF = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士\Script.pvf"

def rol32(x, n):
    x &= 0xFFFFFFFF
    n &= 31
    return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF

f = open(PVF, "rb"); f.seek(4096); page = f.read(4096); f.close()
words = list(struct.unpack_from("<%dI" % (len(page) // 4), page, 0))
C0 = words[0]
print(f"C0 = {C0:#010x}   ROL6(C0) = {rol32(C0,6):#010x}")

def score(k, nwords=256):
    vals = [rol32(w, 6) ^ k for w in words[:nwords]]
    small = sum(1 for v in vals if v < 0x10000)
    ascii_like = sum(1 for v in vals if all(32 <= (v >> s) & 0xFF < 127 for s in (0, 8)))
    zero = sum(1 for v in vals if v == 0)
    return small, ascii_like, zero, vals

best = []
r0 = rol32(C0, 6)
for p0 in range(0x10000):
    k = r0 ^ p0
    small, asc, z, vals = score(k)
    best.append((small + asc * 2 + z * 3, p0, k, small, asc, z))
best.sort(reverse=True)

print("\ntop candidates by structure score:")
for s, p0, k, small, asc, z in best[:6]:
    print(f"  P0={p0:#06x}  K={k:#010x}  score={s:<5} small={small:<4} ascii={asc:<4} zero={z}")
    _, _, _, vals = score(k)
    print("     dwords:", " ".join(f"{v:08x}" for v in vals[:8]))
    print("     bytes :", b"".join(struct.pack("<I", v) for v in vals[:8])[:32].hex(" "))
    txt = b"".join(struct.pack("<I", v) for v in vals[:32])
    print("     text  :", "".join(chr(c) if 32 <= c < 127 else "." for c in txt))
