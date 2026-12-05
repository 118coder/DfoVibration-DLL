"""Decrypt the Script.pvf index with the recovered cipher and parse its structure.

Cipher (verified against a live before/after pair at 0xe691e0):
    P = ROR32(C ^ K, 6)      per 32-bit word, K = 0x8faa5ea7
"""
from __future__ import annotations
import struct, sys, json, os

PVF = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士\Script.pvf"
K = 0x8FAA5EA7
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_decoded"


def ror32(x, n):
    x &= 0xFFFFFFFF
    return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF


def decrypt(buf: bytes, key: int = K) -> bytes:
    n = len(buf) & ~3
    out = bytearray(buf)
    for i in range(0, n, 4):
        c = struct.unpack_from("<I", buf, i)[0]
        struct.pack_into("<I", out, i, ror32(c ^ key, 6))
    return bytes(out)


def find_index_offset(f, needle: bytes) -> int:
    f.seek(0)
    data = f.read(1 << 20)
    return data.find(needle)


def main():
    os.makedirs(OUT, exist_ok=True)
    f = open(PVF, "rb")
    size = os.path.getsize(PVF)
    print("file size", size)

    # the live snapshot started with this; locate it to learn the index offset
    needle = bytes.fromhex("6704b98f6752aa8ffd07f6d2bc02f116")
    off = find_index_offset(f, needle)
    print("index ciphertext offset in file:", off if off >= 0 else "NOT FOUND")

    # header fields
    f.seek(0)
    hdr = f.read(0x30)
    print("header:", hdr.hex(" "))
    for o in range(0, 0x30, 4):
        v = struct.unpack_from("<I", hdr, o)[0]
        print(f"   +{o:#04x} u32 = {v:>12,}  0x{v:08x}")

    if off < 0:
        return

    # decrypt the whole index.  index_size came from the live call (17,290,552).
    idx_size = 17_290_552
    f.seek(off)
    raw = f.read(idx_size)
    print(f"read {len(raw):,} index bytes at {off:#x}")
    dec = decrypt(raw)
    open(os.path.join(OUT, "index_decrypted.bin"), "wb").write(dec)

    nz = sum(1 for b in dec if b)
    print(f"decrypted: {nz/len(dec):.2%} non-zero")
    print("head:", dec[:96].hex(" "))
    print("ascii:", "".join(chr(c) if 32 <= c < 127 else "." for c in dec[:96]))

    # count printable runs (file paths)
    runs, cur = [], 0
    for b in dec:
        if 32 <= b < 127:
            cur += 1
        else:
            if cur >= 4:
                runs.append(cur)
            cur = 0
    print(f"printable runs >=4: {len(runs)}  total chars {sum(runs):,}")
    f.close()


main()
