"""List call targets inside a VA range of DNF_unpacked.exe, with prologue bytes.

Lets us walk the script-pack module and spot the decode routine.
"""
import os, struct, sys, collections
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

def walk(va_start, va_end, max_ins=40000):
    o1, o2 = va2off(va_start), va2off(va_end)
    if o1 is None or o2 is None:
        print("range unmapped"); return
    calls = collections.Counter()
    pushes = []
    for ins in md.disasm(d[o1:o2], va_start):
        if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
            calls[int(ins.op_str, 16)] += 1
        if ins.mnemonic == "push" and ins.op_str.startswith("0x"):
            v = int(ins.op_str, 16)
            if 0x1000000 <= v <= 0x1500000:
                pushes.append((ins.address, v))
        if ins.address - va_start > 0x20000:
            break
    print(f"range {va_start:#x}..{va_end:#x}: {len(calls)} distinct call targets")
    for tgt, n in calls.most_common(40):
        off = va2off(tgt)
        pv = d[off:off + 8].hex(" ") if off is not None else "-"
        print(f"   call {tgt:#010x} x{n:<3} prologue: {pv}")
    if pushes:
        print("   string VA pushes nearby:")
        for a, v in pushes[:20]:
            off = va2off(v)
            if off is None: continue
            s = d[off:off + 80].split(b"\0")[0]
            try: txt = s.decode("gbk", "replace")
            except Exception: txt = repr(s)
            print(f"     {a:#010x} push {v:#x}  -> {txt[:70]!r}")

if __name__ == "__main__":
    a = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0xa90b50
    b = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0xa93000
    walk(a, b)
