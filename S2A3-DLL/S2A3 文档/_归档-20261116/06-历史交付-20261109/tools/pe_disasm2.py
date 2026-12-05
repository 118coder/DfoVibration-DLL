"""Minimal PE disassembler (auto-detects PE32 / PE32+) using capstone.

Ghidra's headless auto-analysis is unusable on this host, so we parse the PE
ourselves, resolve an address by RVA or by symbol name from a map/exports table,
and disassemble just that function.

Usage:
    PE_TARGET=<pe> [PE_SYMS=<map|exports.txt>] pe_disasm.py 0x1c560
    PE_TARGET=<pe> pe_disasm.py 0x1c560:0x1c600        # range, no ret stop
    PE_TARGET=<pe> pe_disasm.py "?name@@..."

Addresses may be given as an RVA (0x1c560) or a full VA (0x140006c560); a VA is
recognised when it is >= image_base.
"""
from __future__ import annotations
import os
import re
import struct
import sys

import capstone

DEFAULT_EXPORTS = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "..", "out", "nengine_exports.txt")


class PE:
    def __init__(self, path):
        self.path = path
        self.data = open(path, "rb").read()
        d = self.data
        e_lfanew = struct.unpack_from("<I", d, 0x3C)[0]
        assert d[e_lfanew:e_lfanew + 4] == b"PE\0\0", "not PE"
        coff = e_lfanew + 4
        machine, nsec = struct.unpack_from("<HH", d, coff)
        opt_size = struct.unpack_from("<H", d, coff + 16)[0]
        opt = coff + 20
        magic = struct.unpack_from("<H", d, opt)[0]
        self.is_64 = magic == 0x20B
        self.machine = machine
        if self.is_64:
            self.image_base = struct.unpack_from("<Q", d, opt + 24)[0]
            self.size_of_image = struct.unpack_from("<I", d, opt + 56)[0]
        else:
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

    def read(self, rva, n):
        off = self.rva_to_off(rva)
        if off is None:
            return b""
        return self.data[off:off + n]

    def mode(self):
        return capstone.CS_MODE_64 if self.is_64 else capstone.CS_MODE_32

    def fmt(self, va):
        return f"0x{va:016X}" if self.is_64 else f"0x{va:08X}"


def load_symbols(path):
    """Read either a tab-separated exports table or an MSVC .map file."""
    table = {}
    if not path or not os.path.exists(path):
        return table
    text = open(path, encoding="utf-8", errors="replace").read()
    if text.lstrip().startswith("df_game_r") or " Preferred load address" in text:
        # MSVC map: " 0001:00007c30  ?name 0000000140008c30 f   Module.obj"
        pat = re.compile(r"^\s+[0-9a-f]{4}:[0-9a-f]{8}\s+(\S+)\s+([0-9a-f]{16})\s+\S+", re.M)
        for m in pat.finditer(text):
            table.setdefault(m.group(1), int(m.group(2), 16))
        return table
    for line in text.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[0].startswith("0x"):
            table[parts[1].strip()] = int(parts[0], 16)
    return table


def make_md(pe):
    md = capstone.Cs(capstone.CS_ARCH_X86, pe.mode())
    md.detail = False
    return md


def disasm(pe, rva, max_bytes=8192, stop_at_ret=True):
    md = make_md(pe)
    code = pe.read(rva, max_bytes)
    va = pe.image_base + rva
    out = []
    last = va
    for ins in md.disasm(code, va):
        out.append(f"  {pe.fmt(ins.address)}  {ins.bytes.hex():<24} {ins.mnemonic} {ins.op_str}")
        last = ins.address + ins.size
        if stop_at_ret and ins.mnemonic in ("ret", "retn"):
            break
        if ins.mnemonic == "int3":
            break
    return "\n".join(out), last


def disasm_range(pe, rva, end_rva):
    md = make_md(pe)
    code = pe.read(rva, end_rva - rva)
    va = pe.image_base + rva
    out = []
    for ins in md.disasm(code, va):
        out.append(f"  {pe.fmt(ins.address)}  {ins.bytes.hex():<24} {ins.mnemonic} {ins.op_str}")
    return "\n".join(out)


def resolve(pe, token, syms):
    """Accept '0x<rva>', '0x<va>', a range 'a:b', or a symbol name."""
    if token in syms:
        va = syms[token]
        rva = va - pe.image_base
        return rva, token
    if token.startswith("0x"):
        v = int(token, 16)
        if v >= pe.image_base:
            return v - pe.image_base, f"<va 0x{v:X}>"
        return v, f"<rva 0x{v:X}>"
    return None, None


def main():
    path = os.environ.get("PE_TARGET")
    if not path:
        print("set PE_TARGET to the PE file", file=sys.stderr)
        return 2
    pe = PE(path)
    sym_path = os.environ.get("PE_SYMS", DEFAULT_EXPORTS)
    syms = load_symbols(sym_path)
    print(f"{os.path.basename(path)}  PE{'32+' if pe.is_64 else '32'}  "
          f"machine=0x{pe.machine:04X}  image_base={pe.fmt(pe.image_base)}  "
          f"sections={len(pe.sections)}  symbols={len(syms)}")
    for name in sys.argv[1:]:
        if ":" in name and not name.startswith(("http",)):
            a, b = name.split(":")
            rva, _ = resolve(pe, a, syms)
            end, _ = resolve(pe, b, syms)
            print(f"\n==== range {pe.fmt(pe.image_base + rva)}..{pe.fmt(pe.image_base + end)} ====")
            print(disasm_range(pe, rva, end))
            continue
        rva, label = resolve(pe, name, syms)
        if rva is None:
            print(f"\n!! not found: {name}")
            continue
        print(f"\n==== {label}  va={pe.fmt(pe.image_base + rva)} ====")
        text, end = disasm(pe, rva)
        print(text)
        print(f"  -- next {pe.fmt(end)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
