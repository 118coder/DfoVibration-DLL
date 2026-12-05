"""Find the per-file payload transform.

The index gives (size, f2, offset, f4) per file.  f2 looks like a checksum but may
be the per-file key.  Try every sane combination and score by plaintext quality.
"""
from __future__ import annotations
import struct, zlib, sys

PVF = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士\Script.pvf"
IDX = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_decoded\index_decrypted.bin"
PAYLOAD = 0x107D570
K = 0x8FAA5EA7


def ror32(x, n):
    x &= 0xFFFFFFFF
    return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF


def rol32(x, n):
    x &= 0xFFFFFFFF
    return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF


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


def wordop(buf, fn):
    n = len(buf) & ~3
    out = bytearray(buf)
    for i in range(0, n, 4):
        c = struct.unpack_from("<I", buf, i)[0]
        struct.pack_into("<I", out, i, fn(c))
    return bytes(out)


def quality(b):
    """Higher is better: printable ratio + text-ish structure."""
    if not b:
        return -1
    pr = sum(1 for x in b if 9 <= x <= 13 or 32 <= x < 127) / len(b)
    z = 1.0 if b[:2] in (b"\x78\x9c", b"\x78\x01", b"\x78\xda") else 0.0
    br = b.count(b"[") + b.count(b"]") + b.count(b"\n")
    return pr * 2 + z * 3 + min(br, 40) / 40


def main():
    recs = load_index()
    f = open(PVF, "rb")
    picks = [r for r in recs if r[0].endswith((".ani", ".equ", ".act", ".stk"))][:3]
    for name, (size, f2, off, f4) in picks:
        f.seek(PAYLOAD + off)
        raw = f.read(size)
        print("=" * 96)
        print(f"{name}  size={size}  f2={f2:#010x}  f4={f4}")
        print("  raw:", raw[:20].hex(" "))
        keys = {
            "K": K, "f2": f2, "f4": f4, "f2^K": f2 ^ K, "f4^K": f4 ^ K,
            "~f2": ~f2 & 0xFFFFFFFF, "~f4": ~f4 & 0xFFFFFFFF,
            "f2+f4": (f2 + f4) & 0xFFFFFFFF,
        }
        best = []
        for kn, kv in keys.items():
            for tn, fn in (
                ("ROR(C^k,6)", lambda c, k=kv: ror32(c ^ k, 6)),
                ("ROL(C^k,6)", lambda c, k=kv: rol32(c ^ k, 6)),
                ("ROR(C,6)^k", lambda c, k=kv: ror32(c, 6) ^ k),
                ("ROL(C,6)^k", lambda c, k=kv: rol32(c, 6) ^ k),
                ("C^k", lambda c, k=kv: c ^ k),
            ):
                dec = wordop(raw, fn)
                q = quality(dec)
                best.append((q, kn, tn, dec))
        best.sort(key=lambda x: -x[0])
        for q, kn, tn, dec in best[:3]:
            print(f"   q={q:6.3f}  key={kn:<6} {tn:<12} head={dec[:16].hex(' ')}")
            try:
                z = zlib.decompress(dec)
                print(f"        zlib OK -> {len(z)} bytes: {z[:60].hex(' ')}")
            except Exception:
                pass
            print("        txt:", "".join(chr(c) if 32 <= c < 127 else "." for c in dec[:48]))
    f.close()


main()
