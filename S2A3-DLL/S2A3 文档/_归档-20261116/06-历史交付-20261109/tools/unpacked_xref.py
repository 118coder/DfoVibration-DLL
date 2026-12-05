"""Prove that DNF_unpacked.exe is analysable: find code xrefs to the PVF strings.

On the packed client every one of these lookups returned 0 references, which is
why the PVF codec looked unreachable.  On the dumped image the code is real, so
the references should resolve.
"""
import os, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

P = r"<USERPROFILE>\Desktop\DNF一键包\client\DNF_unpacked.exe"
d = open(P, "rb").read()
BASE = 0x400000
md = Cs(CS_ARCH_X86, CS_MODE_32)

# sections (from the header dump)
nsec = 17
e = struct.unpack_from("<I", d, 0x3C)[0]
coff = e + 4
opt = coff + 20
optsz = struct.unpack_from("<H", d, coff + 16)[0]
sec = opt + optsz
S = []
for i in range(nsec):
    o = sec + i * 40
    nm = d[o:o + 8].rstrip(b"\0").decode("latin1")
    vs, va, rs, rp = struct.unpack_from("<IIII", d, o + 8)
    S.append((nm, va, vs, rp, rs))

def va2off(va):
    rva = va - BASE
    for nm, sva, vs, srp, rs in S:
        if sva <= rva < sva + max(vs, rs) and (rva - sva) < rs:
            return srp + (rva - sva)
    return None

def off2va(off):
    for nm, sva, vs, srp, rs in S:
        if srp <= off < srp + rs:
            return BASE + sva + (off - srp)
    return None

TARGETS = [
    b"NeoplePack_Bill",
    b"Neople Img File",
    b"DNF_SCRIPT_PACK",
    b"!ScriptPacks",
    b"SCRIPT FILE LIST LOAD FAIL",
    b"Script/Etc/ScreenShotPosInfo.etc",
    b"Pack::PackSet::get failed",
]

for t in TARGETS:
    i = d.find(t)
    if i < 0:
        print(f"{t.decode():38} absent"); continue
    va = off2va(i)
    if va is None:
        print(f"{t.decode():38} at {i:#x} (unmapped)"); continue
    pat = struct.pack("<I", va)
    refs = []
    pos = 0
    while True:
        j = d.find(pat, pos)
        if j < 0: break
        refs.append(j); pos = j + 1
    print("=" * 96)
    print(f"{t.decode()}  va={va:#x}  dword-refs={len(refs)}  {[hex(off2va(r) or 0) for r in refs[:6]]}")
    for r in refs[:2]:
        sva = off2va(r)
        start = r - 0x40
        print(f"  --- code around ref at va {sva:#x} ---")
        for ins in md.disasm(d[start:r + 0x40], off2va(start) or 0):
            print(f"   {ins.address:08x}  {ins.bytes.hex():<20} {ins.mnemonic:<8}{ins.op_str}")
