"""Decrypt individual PVF payload files and show their content."""
from __future__ import annotations
import struct, sys, os, json

PVF = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士\Script.pvf"
IDX = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_decoded\index_decrypted.bin"
PAYLOAD = 0x107D570
K = 0x8FAA5EA7


def ror32(x, n):
    x &= 0xFFFFFFFF
    return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF


def decrypt(buf, key=K):
    n = len(buf) & ~3
    out = bytearray(buf)
    for i in range(0, n, 4):
        c = struct.unpack_from("<I", buf, i)[0]
        struct.pack_into("<I", out, i, ror32(c ^ key, 6))
    return bytes(out)


def load_index():
    d = open(IDX, "rb").read()
    recs, p = [], 4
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
    return recs


def main():
    recs = load_index()
    print(f"records: {len(recs):,}")
    f = open(PVF, "rb")
    show = [r for r in recs if r[0].endswith((".equ", ".stk", ".act", ".ani", ".qst"))][:6]
    show.insert(0, recs[0])
    for name, (size, csum, off, f4) in show:
        f.seek(PAYLOAD + off)
        raw = f.read(size)
        dec = decrypt(raw)
        print("=" * 100)
        print(f"{name}   size={size:,} off={off:,} csum={csum:#010x} f4={f4:,}")
        print("  raw head:", raw[:24].hex(" "))
        print("  dec head:", dec[:24].hex(" "))
        txt = dec.decode("gbk", "replace")
        print("  text:")
        for line in txt.splitlines()[:14]:
            print("   |", line)
    f.close()


main()
