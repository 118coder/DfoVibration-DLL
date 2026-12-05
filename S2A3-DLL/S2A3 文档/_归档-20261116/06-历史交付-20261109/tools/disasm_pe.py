"""Disassemble a VA range in an arbitrary PE (default: nengine.dll).

Used to read the exact field order of CNAnimation::Load, the .ani parser.
"""
from __future__ import annotations
import struct, sys, os
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DEFAULT = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士\nengine.dll"


def load(path):
    d = open(path, "rb").read()
    e = struct.unpack_from("<I", d, 0x3C)[0]
    coff = e + 4
    nsec = struct.unpack_from("<H", d, coff + 2)[0]
    optsz = struct.unpack_from("<H", d, coff + 16)[0]
    opt = coff + 20
    base = struct.unpack_from("<I", d, opt + 28)[0]
    sec = opt + optsz
    S = []
    for i in range(nsec):
        o = sec + i * 40
        nm = d[o:o + 8].rstrip(b"\0").decode("latin1")
        vs, va, rs, rp = struct.unpack_from("<IIII", d, o + 8)
        S.append((nm, va, vs, rp, rs))
    return d, base, S


def mk(d, base, S):
    def va2off(va):
        rva = va - base
        for nm, sva, vs, srp, rs in S:
            if sva <= rva < sva + max(vs, rs) and (rva - sva) < rs:
                return srp + (rva - sva)
        return None

    def off2va(off):
        for nm, sva, vs, srp, rs in S:
            if srp <= off < srp + rs:
                return base + sva + (off - srp)
        return None
    return va2off, off2va


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    start = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x10004EF0
    length = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0x200
    d, base, S = load(path)
    va2off, off2va = mk(d, base, S)
    print(f"{os.path.basename(path)}  base={base:#x}")
    for nm, va, vs, rp, rs in S:
        print(f"   {nm:10} va={va:#010x} vsz={vs:#09x} raw={rp:#09x}s")
    o = va2off(start)
    if o is None:
        print("VA unmapped"); return
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    print(f"\n--- {start:#x} ---")
    for ins in md.disasm(d[o:o + length], start):
        print(f"  {ins.address:08x}  {ins.bytes.hex():<20} {ins.mnemonic:<8}{ins.op_str}")


main()
