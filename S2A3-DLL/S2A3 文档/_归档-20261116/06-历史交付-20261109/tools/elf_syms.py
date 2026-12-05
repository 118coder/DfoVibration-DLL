"""Read an ELF .symtab and locate functions by name (32-bit x86 server binary).

The official df_game_r is an unstripped ELF32 ET_EXEC, so symbol names and
addresses live in the same file -- no build alignment needed.

Usage:
    elf_syms.py --find computeHpDamageSDC checkIsCriticalSDC
    elf_syms.py --grep damage
    elf_syms.py --stats
"""
from __future__ import annotations
import os
import struct
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ELF = r"E:\BaiduNetdiskDownload\70S2复古登录器\70S2复古登录器\服务器钥匙+等级补丁\df_game_r"

STT = {0: "NOTYPE", 1: "OBJECT", 2: "FUNC", 3: "SECTION", 4: "FILE", 5: "COMMON", 6: "TLS"}
SHT_SYMTAB = 2
SHT_DYNSYM = 11


class ELF32:
    def __init__(self, path):
        self.path = path
        self.d = open(path, "rb").read()
        d = self.d
        assert d[:4] == b"\x7fELF" and d[4] == 1, "not ELF32"
        self.is64 = False
        (self.e_type, self.e_machine) = struct.unpack_from("<HH", d, 16)
        self.entry = struct.unpack_from("<I", d, 24)[0]
        self.shoff = struct.unpack_from("<I", d, 0x20)[0]
        self.shentsize, self.shnum = struct.unpack_from("<HH", d, 0x2E)
        self.shstrndx = struct.unpack_from("<H", d, 0x32)[0]
        self.sections = []
        for i in range(self.shnum):
            o = self.shoff + i * self.shentsize
            (name, stype, flags, addr, off, size, link, info, align, entsize) = struct.unpack_from(
                "<IIIIIIIIII", d, o)
            self.sections.append(dict(name_off=name, type=stype, flags=flags, addr=addr,
                                      off=off, size=size, link=link, info=info,
                                      align=align, entsize=entsize))
        strtab = self.sections[self.shstrndx]
        base = strtab["off"]
        for s in self.sections:
            s["name"] = self._cstr(base + s["name_off"])

    def _cstr(self, off):
        end = self.d.find(b"\0", off)
        return self.d[off:end].decode("latin1")

    def symbols(self):
        """Yield (name, value, size, type, shndx) for every symbol."""
        for s in self.sections:
            if s["type"] not in (SHT_SYMTAB, SHT_DYNSYM):
                continue
            strtab = self.sections[s["link"]]
            strbase = strtab["off"]
            ent = s["entsize"] or 16
            raw = self.d[s["off"]:s["off"] + s["size"]]
            for i in range(len(raw) // ent):
                nm, val, size, info, other, shndx = struct.unpack_from("<IIIBBH", raw, i * ent)
                if nm == 0:
                    continue
                yield (self._cstr(strbase + nm), val, size, info & 0xF, shndx)

    def read_va(self, va, n):
        for s in self.sections:
            if s["addr"] and s["addr"] <= va < s["addr"] + s["size"]:
                off = s["off"] + (va - s["addr"])
                return self.d[off:off + n]
        return b""


def main():
    elf = ELF32(ELF)
    print(f"{os.path.basename(ELF)}  ELF32  type={elf.e_type}  machine={elf.e_machine}  "
          f"entry=0x{elf.entry:08X}  sections={elf.shnum}")
    for s in elf.sections:
        if s["name"] in (".text", ".rodata", ".data", ".symtab", ".strtab", ".bss"):
            print(f"  {s['name']:<9} addr=0x{s['addr']:08X} off=0x{s['off']:08X} size=0x{s['size']:X}")

    syms = list(elf.symbols())
    funcs = [s for s in syms if s[3] == 2]
    print(f"符号总数 {len(syms):,}  其中 FUNC {len(funcs):,}")

    if "--stats" in sys.argv:
        return

    names = None
    if "--find" in sys.argv:
        names = sys.argv[sys.argv.index("--find") + 1:]
    elif "--grep" in sys.argv:
        pat = sys.argv[sys.argv.index("--grep") + 1].lower()
        sel = [s for s in funcs if pat in s[0].lower() and s[1]]
        for n, v, sz, t, sh in sorted(sel, key=lambda x: x[1])[:40]:
            print(f"  0x{v:08X}  {sz:>6}  {n}")
        print(f"命中 {len(sel)} 个")
        return

    if names:
        for want in names:
            hit = [s for s in funcs if s[0] == want or want in s[0]]
            if not hit:
                print(f"  {want:<36} 未找到")
                continue
            for n, v, sz, t, sh in hit[:2]:
                print(f"  0x{v:08X}  {sz:>6}  {n}")


if __name__ == "__main__":
    main()
