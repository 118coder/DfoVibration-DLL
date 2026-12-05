"""Minimal PE32 disassembler for nengine.dll using capstone.

Ghidra's headless auto-analysis is unusable on this host (30+ minutes of CPU
without finishing the import), so we parse the PE ourselves, resolve an export
by its mangled name, and disassemble just that function.
"""
from __future__ import annotations
import os
import struct, sys

import capstone

EXPORTS = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\nengine_exports.txt"


class PE:
    def __init__(self, path):
        self.data = open(path, "rb").read()
        d = self.data
        e_lfanew = struct.unpack_from("<I", d, 0x3C)[0]
        assert d[e_lfanew:e_lfanew + 4] == b"PE\0\0", "not PE"
        coff = e_lfanew + 4
        nsec = struct.unpack_from("<H", d, coff + 2)[0]
        opt_size = struct.unpack_from("<H", d, coff + 16)[0]
        opt = coff + 20
        self.image_base = struct.unpack_from("<I", d, opt + 28)[0]
        self.size_of_image = struct.unpack_from("<I", d, opt + 56)[0]
        sec = opt + opt_size
        self.sections = []
        for i in range(nsec):
            off = sec + i * 40
            name = d[off:off + 8].rstrip(b"\0").decode("latin1")
            vsize, va, rawsize, rawptr = struct.unpack_from("<IIII", d, off + 8)
            self.sections.append((name, va, max(vsize, rawsize), rawptr, rawsize))

    def rva_to_off(self, rva):
        for name, va, size, rawptr, rawsize in self.sections:
            if va <= rva < va + size:
                delta = rva - va
                if delta < rawsize:
                    return rawptr + delta
                return None
        return None

    def off_to_rva(self, off):
        for name, va, size, rawptr, rawsize in self.sections:
            if rawptr <= off < rawptr + rawsize:
                return va + (off - rawptr)
        return None

    def read(self, rva, n):
        off = self.rva_to_off(rva)
        if off is None:
            return b""
        return self.data[off:off + n]


def load_exports():
    table = {}
    for line in open(EXPORTS, encoding="utf-8", errors="replace"):
        parts = line.rstrip("\n").split("\t")
        if len(parts) >= 2 and parts[0].startswith("0x"):
            table[parts[1].strip()] = int(parts[0], 16)
    return table


def disasm(pe, rva, max_bytes=4096, noret_stop=True):
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = False
    code = pe.read(rva, max_bytes)
    va = pe.image_base + rva
    out = []
    last = 0
    for ins in md.disasm(code, va):
        out.append(f"  0x{ins.address:08X}  {ins.bytes.hex():<20} {ins.mnemonic} {ins.op_str}")
        last = ins.address + ins.size
        if noret_stop and ins.mnemonic == "ret":
            break
        if ins.mnemonic == "int3":
            break
    return "\n".join(out), last


def disasm_range(pe, rva, end_rva):
    """Disassemble [rva, end_rva) without stopping at the first ret."""
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = False
    code = pe.read(rva, end_rva - rva)
    va = pe.image_base + rva
    out = []
    for ins in md.disasm(code, va):
        out.append(f"  0x{ins.address:08X}  {ins.bytes.hex():<20} {ins.mnemonic} {ins.op_str}")
    return "\n".join(out)


def main():
    path = os.environ.get(
        "PE_TARGET",
        r"<USERPROFILE>\Desktop\DNF一键包\client\nengine.dll")
    pe = PE(path)
    ex = load_exports()
    print(f"image base 0x{pe.image_base:08X}, sections: "
          + ", ".join(f"{n}@0x{va:X}" for n, va, *_ in pe.sections))
    wants = sys.argv[1:] or ["??0CNAni@nengine@@QAE@PAVCNImagePack@1@K@Z"]
    for name in wants:
        if ":" in name:
            a, b = name.split(":")
            print(f"\n==== range 0x{int(a,16):X}..0x{int(b,16):X} ====")
            print(disasm_range(pe, int(a, 16), int(b, 16)))
            continue
        if name.startswith("0x"):
            rva = int(name, 16)
        else:
            rva = ex.get(name)
        if rva is None:
            print(f"\n!! export not found: {name}")
            continue
        label = name if not name.startswith("0x") else f"<rva 0x{rva:X}>"
        print(f"\n==== {label}  rva=0x{rva:X} va=0x{pe.image_base + rva:08X} ====")
        text, end = disasm(pe, rva)
        print(text)
        print(f"  -- ends at 0x{end:08X}")


if __name__ == "__main__":
    main()
