"""Disassemble a window around one or more VAs in DNF_unpacked.exe."""
import os, struct, sys
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

P = r"<USERPROFILE>\Desktop\DNF一键包\client\DNF_unpacked.exe"
BASE = 0x400000
d = open(P, "rb").read()

e = struct.unpack_from("<I", d, 0x3C)[0]
coff = e + 4
nsec = struct.unpack_from("<H", d, coff + 2)[0]
optsz = struct.unpack_from("<H", d, coff + 16)[0]
opt = coff + 20
sec = opt + optsz
S = []
for i in range(nsec):
    o = sec + i * 40
    vs, va, rs, rp = struct.unpack_from("<IIII", d, o + 8)
    S.append((va, vs, rp, rs))

def va2off(va):
    rva = va - BASE
    for sva, vs, srp, rs in S:
        if sva <= rva < sva + max(vs, rs) and (rva - sva) < rs:
            return srp + (rva - sva)
    return None

def off2va(off):
    for sva, vs, srp, rs in S:
        if srp <= off < srp + rs:
            return BASE + sva + (off - srp)
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)

def show(va, before=0x80, after=0xA0, mark=None):
    off = va2off(va)
    if off is None:
        print(f"  {va:#x} unmapped"); return
    start = max(0, off - before)
    print(f"--- va {va:#x} (file {off:#x}) ---")
    for ins in md.disasm(d[start:off + after], off2va(start) or 0):
        m = ""
        if mark and ins.address == mark: m = "   <<<<<"
        if ins.address == va: m = "   <<<<< HERE"
        print(f"   {ins.address:08x}  {ins.bytes.hex():<20} {ins.mnemonic:<8}{ins.op_str}{m}")

if __name__ == "__main__":
    targets = [int(x, 16) for x in sys.argv[1:]] or [0xa9119c]
    for t in targets:
        show(t)
        print()
