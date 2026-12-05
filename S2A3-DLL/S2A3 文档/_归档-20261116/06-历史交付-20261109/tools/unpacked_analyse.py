"""Static analysis of the unpacked client (DNF_unpacked.exe).

The packed DNF.exe had no code references at all; the dumped image does.
This tool scans for PVF / script / pack strings, resolves dword xrefs and
disassembles around every hit, with the enclosing function prologue detected.
"""
from __future__ import annotations
import os, re, struct, sys, collections
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

P = r"<USERPROFILE>\Desktop\DNF一键包\client\DNF_unpacked.exe"
BASE = 0x400000


class PE:
    def __init__(self, path):
        self.path = path
        self.d = open(path, "rb").read()
        e = struct.unpack_from("<I", self.d, 0x3C)[0]
        coff = e + 4
        nsec = struct.unpack_from("<H", self.d, coff + 2)[0]
        optsz = struct.unpack_from("<H", self.d, coff + 16)[0]
        opt = coff + 20
        self.base = struct.unpack_from("<I", self.d, opt + 28)[0]
        sec = opt + optsz
        self.S = []
        for i in range(nsec):
            o = sec + i * 40
            nm = self.d[o:o + 8].rstrip(b"\0").decode("latin1")
            vs, va, rs, rp = struct.unpack_from("<IIII", self.d, o + 8)
            ch = struct.unpack_from("<I", self.d, o + 36)[0]
            self.S.append(dict(name=nm, va=va, vs=vs, raw=rp, rs=rs, ch=ch))

    def va2off(self, va):
        rva = va - self.base
        for s in self.S:
            if s["va"] <= rva < s["va"] + max(s["vs"], s["rs"]):
                off = s["raw"] + (rva - s["va"])
                if rva - s["va"] < s["rs"]:
                    return off
        return None

    def off2va(self, off):
        for s in self.S:
            if s["raw"] <= off < s["raw"] + s["rs"]:
                return self.base + s["va"] + (off - s["raw"])
        return None

    def find_refs(self, va, limit=40):
        pat = struct.pack("<I", va)
        out, pos = [], 0
        while True:
            i = self.d.find(pat, pos)
            if i < 0: break
            out.append(i); pos = i + 1
            if len(out) >= limit: break
        return out

    def func_start(self, off, back=0x800):
        """Walk back to a plausible function prologue."""
        lo = max(0, off - back)
        best = None
        for i in range(off, lo, -1):
            if self.d[i] == 0x55 and self.d[i + 1] == 0x8B and self.d[i + 2] == 0xEC:
                best = i
            elif self.d[i:i + 3] in (b"\x6a\xff\x68",) and best is None:
                best = i
        return best or off


def main():
    pe = PE(P)
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    print(f"{os.path.basename(P)}  size={len(pe.d):,}  base={pe.base:#x}")
    for s in pe.S:
        print(f"   {s['name']:10} va={s['va']:#09x} vsz={s['vs']:#09x} raw={s['raw']:#09x} rawsz={s['rs']:#09x}")

    NEEDLES = [
        b"Script.pvf", b"script.pvf", b".pvf", b"pvf",
        b"DNF_SCRIPT_PACK", b"!ScriptPacks", b"ScriptPacks",
        b"SCRIPT FILE LIST LOAD FAIL", b"Pack::PackSet",
        b"Script/Etc", b"13ff9a94",
        b"NeoplePack_Bill", b"Neople Img File",
    ]
    print("\n" + "=" * 100)
    print("string hits")
    hits = {}
    for n in NEEDLES:
        offs = []
        pos = 0
        while True:
            i = pe.d.find(n, pos)
            if i < 0: break
            va = pe.off2va(i)
            if va is not None:
                offs.append((i, va))
            pos = i + 1
            if len(offs) >= 6: break
        if offs:
            hits[n] = offs
            print(f"  {n.decode():32} {len(offs)}x  {[hex(va) for _, va in offs]}")
        else:
            print(f"  {n.decode():32} -")

    print("\n" + "=" * 100)
    print("xrefs + disassembly")
    for n, offs in hits.items():
        for i, va in offs[:2]:
            refs = pe.find_refs(va)
            if not refs:
                continue
            print("-" * 100)
            print(f"{n.decode()}  va={va:#x}  refs={len(refs)}")
            for r in refs[:3]:
                fs = pe.func_start(r)
                fva = pe.off2va(fs)
                print(f"  xref at va {pe.off2va(r):#x}   (function ~{fva:#x})")
                start = fs
                for ins in md.disasm(pe.d[start:r + 0x30], pe.off2va(start) or 0):
                    mark = "  <<<" if ins.address == pe.off2va(r) else ""
                    print(f"   {ins.address:08x}  {ins.bytes.hex():<20} {ins.mnemonic:<8}{ins.op_str}{mark}")
                print()


if __name__ == "__main__":
    main()
