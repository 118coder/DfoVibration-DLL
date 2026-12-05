"""Find code that references a 32-bit absolute address in the ELF df_game_r.

In 32-bit x86 an absolute reference appears as a raw 4-byte immediate, so a byte
scan of .text is enough; we then map each hit to the enclosing symbol.

Usage: elf_xrefs.py 0x093F5D50
"""
from __future__ import annotations
import os
import struct
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ELF = r"E:\BaiduNetdiskDownload\70S2复古登录器\70S2复古登录器\服务器钥匙+等级补丁\df_game_r"


class ELF32:
    def __init__(self, path):
        self.d = open(path, "rb").read()
        d = self.d
        self.shoff = struct.unpack_from("<I", d, 0x20)[0]
        self.shentsize, self.shnum = struct.unpack_from("<HH", d, 0x2E)
        self.shstrndx = struct.unpack_from("<H", d, 0x32)[0]
        self.sections = []
        for i in range(self.shnum):
            o = self.shoff + i * self.shentsize
            f = struct.unpack_from("<IIIIIIIIII", d, o)
            self.sections.append(dict(name_off=f[0], type=f[1], addr=f[3], off=f[4],
                                      size=f[5], link=f[6], entsize=f[9]))
        base = self.sections[self.shstrndx]["off"]
        for s in self.sections:
            end = d.find(b"\0", base + s["name_off"])
            s["name"] = d[base + s["name_off"]:end].decode("latin1")
        self.funcs = None

    def load_funcs(self):
        out = []
        for s in self.sections:
            if s["type"] != 2:
                continue
            strbase = self.sections[s["link"]]["off"]
            ent = s["entsize"] or 16
            raw = self.d[s["off"]:s["off"] + s["size"]]
            for i in range(len(raw) // ent):
                nm, val, size, info, _o, shndx = struct.unpack_from("<IIIBBH", raw, i * ent)
                if nm == 0 or (info & 0xF) != 2 or size == 0:
                    continue
                end = self.d.find(b"\0", strbase + nm)
                out.append((val, size, self.d[strbase + nm:end].decode("latin1")))
        out.sort()
        self.funcs = out
        return out

    def enclosing(self, va):
        best = None
        for start, size, name in self.funcs:
            if start <= va < start + size:
                best = (start, size, name)
            elif start > va:
                break
        return best


def main():
    if len(sys.argv) < 2:
        print("usage: elf_xrefs.py 0xADDR")
        return 2
    target = int(sys.argv[1], 16)
    elf = ELF32(ELF)
    text = [s for s in elf.sections if s["name"] == ".text"][0]
    raw = elf.d[text["off"]:text["off"] + text["size"]]
    pat = struct.pack("<I", target)

    hits = []
    start = 0
    while True:
        k = raw.find(pat, start)
        if k < 0:
            break
        hits.append(text["addr"] + k)
        start = k + 1

    print(f"0x{target:08X} 在 .text 中被引用 {len(hits)} 次")
    if not hits:
        return 0

    syms = {v: (sz, nm) for v, sz, nm in elf.load_funcs()}
    byfn = {}
    for va in hits:
        fn = elf.enclosing(va)
        key = fn[0] if fn else 0
        byfn.setdefault(key, []).append(va)

    for fnaddr, vas in sorted(byfn.items()):
        sz, nm = syms.get(fnaddr, (0, "<未知函数>"))
        print(f"\n  函数 0x{fnaddr:08X}  ({sz} B)  {nm}")
        print(f"    引用点: " + ", ".join(f"0x{v:08X}" for v in vas[:8]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
