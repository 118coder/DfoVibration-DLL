"""Verify the PVF index cipher: P = ROL32(C, 6) XOR K.

Found at 0xe691c0 in DNF_unpacked.exe.  This tool reads the global key candidate,
tries the transform on the real index and looks for the tell-tale structure of a
decoded tree (small ints, ASCII names, long zero runs).
"""
import os, struct, sys, collections

PVF = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士\Script.pvf"
EXE = r"<USERPROFILE>\Desktop\DNF一键包\client\DNF_unpacked.exe"
BASE = 0x400000
KEY_GLOBAL = 0x1abb1ac          # mov edx, dword ptr [0x1abb1ac]

exe = open(EXE, "rb").read()


def va2off(va):
    # sections of DNF_unpacked.exe: va == file offset for the code/data sections
    return va - BASE


koff = va2off(KEY_GLOBAL)
print(f"key global at file {koff:#x}")
for off in (koff, koff - 4, koff + 4):
    v = struct.unpack_from("<I", exe, off)[0]
    print(f"  dword @{off:#x} = {v:#010x}")

f = open(PVF, "rb")
f.seek(4096)
idx = f.read(4096)       # first page of the index region
f.close()


def rol32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF


def ror32(x, n):
    n &= 31
    return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF


def apply_cipher(data: bytes, key: int, rotate=rol32) -> bytes:
    out = bytearray(data)
    for i in range(0, len(data) - 3, 4):
        c = struct.unpack_from("<I", data, i)[0]
        p = rotate(c, 6) ^ key
        struct.pack_into("<I", out, i, p)
    return bytes(out)


def score(b: bytes):
    zeros = b.count(0) / len(b)
    printable = sum(1 for x in b if 32 <= x < 127) / len(b)
    lownib = sum(1 for x in b if (x >> 4) == 0) / len(b)
    return zeros, printable, lownib


print("\nciphertext page:")
print("  ", idx[:64].hex(" "))
print("   zeros=%.4f printable=%.3f" % score(idx)[:2])

cands = {0x00000000: "zero", struct.unpack_from("<I", exe, koff)[0]: "file@key"}
for k, label in list(cands.items()):
    for rot, rname in ((rol32, "ROL6"), (ror32, "ROR6")):
        dec = apply_cipher(idx, k, rot)
        z, p, ln = score(dec)
        flag = "   <<<" if (z > 0.05 or p > 0.75) else ""
        print(f"\nkey={k:#010x} ({label}) rot={rname}")
        print(f"   zeros={z:.4f} printable={p:.3f} hi-nibble0={ln:.3f}{flag}")
        print("   head:", dec[:64].hex(" "))
        print("   ascii:", "".join(chr(x) if 32 <= x < 127 else "." for x in dec[:64]))
