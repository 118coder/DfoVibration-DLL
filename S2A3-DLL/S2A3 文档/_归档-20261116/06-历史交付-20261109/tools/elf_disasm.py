"""Disassemble a function inside the ELF32 df_game_r by symbol name or address.

Usage:
    elf_disasm.py _Z21getDefenseRateDamagerRfS_P23STComputeDamageVariablePv
    elf_disasm.py 0x08095810 [max_insns]
    elf_disasm.py --struct STComputeDamageVariable   # find its definition site
"""
from __future__ import annotations
import os
import struct
import sys

import capstone

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ELF = r"E:\BaiduNetdiskDownload\70S2复古登录器\70S2复古登录器\服务器钥匙+等级补丁\df_game_r"


class ELF32:
    def __init__(self, path):
        self.d = open(path, "rb").read()
        d = self.d
        self.e_machine = struct.unpack_from("<H", d, 18)[0]
        self.entry = struct.unpack_from("<I", d, 24)[0]
        self.shoff = struct.unpack_from("<I", d, 0x20)[0]
        self.shentsize, self.shnum = struct.unpack_from("<HH", d, 0x2E)
        self.shstrndx = struct.unpack_from("<H", d, 0x32)[0]
        self.sections = []
        for i in range(self.shnum):
            o = self.shoff + i * self.shentsize
            f = struct.unpack_from("<IIIIIIIIII", d, o)
            self.sections.append(dict(name_off=f[0], type=f[1], flags=f[2], addr=f[3],
                                      off=f[4], size=f[5], link=f[6], entsize=f[9]))
        base = self.sections[self.shstrndx]["off"]
        for s in self.sections:
            end = d.find(b"\0", base + s["name_off"])
            s["name"] = d[base + s["name_off"]:end].decode("latin1")
        self._syms = None

    def symbols(self):
        if self._syms is not None:
            return self._syms
        out = []
        for s in self.sections:
            if s["type"] not in (2, 11):
                continue
            strbase = self.sections[s["link"]]["off"]
            ent = s["entsize"] or 16
            raw = self.d[s["off"]:s["off"] + s["size"]]
            for i in range(len(raw) // ent):
                nm, val, size, info, _o, shndx = struct.unpack_from("<IIIBBH", raw, i * ent)
                if nm == 0:
                    continue
                end = self.d.find(b"\0", strbase + nm)
                out.append((self.d[strbase + nm:end].decode("latin1"), val, size, info & 0xF, shndx))
        self._syms = out
        return out

    def read_va(self, va, n):
        for s in self.sections:
            if s["addr"] and s["addr"] <= va < s["addr"] + s["size"]:
                off = s["off"] + (va - s["addr"])
                return self.d[off:off + n]
        return b""

    def sec_of(self, va):
        for s in self.sections:
            if s["addr"] and s["addr"] <= va < s["addr"] + s["size"]:
                return s["name"], s["addr"]
        return None, None


def find(elf, token):
    syms = elf.symbols()
    if token.startswith("0x"):
        va = int(token, 16)
        for n, v, sz, t, sh in syms:
            if v == va and t == 2:
                return va, sz, n
        return va, 0, "<无符号>"
    exact = [s for s in syms if s[0] == token and s[3] == 2]
    if exact:
        return exact[0][1], exact[0][2], exact[0][0]
    part = [s for s in syms if token in s[0] and s[3] == 2]
    if part:
        return part[0][1], part[0][2], part[0][0]
    return None, None, None


def main():
    elf = ELF32(ELF)
    if len(sys.argv) < 2:
        print(f"符号 {len(elf.symbols()):,}")
        return
    token = sys.argv[1]
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 200
    va, size, name = find(elf, token)
    if va is None:
        print(f"未找到 {token}")
        return
    if not size:
        size = 400
    print(f"{name}\n  va=0x{va:08X}  size={size} B  section={elf.sec_of(va)[0]}")

    code = elf.read_va(va, size)
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True
    n = 0
    calls = []
    for ins in md.disasm(code, va):
        print(f"  {ins.address:08X}  {ins.bytes.hex():<20} {ins.mnemonic} {ins.op_str}")
        if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
            calls.append(int(ins.op_str, 16))
        n += 1
        if n >= limit:
            break
    if calls:
        syms = {v: nm for nm, v, sz, t, sh in elf.symbols() if t == 2}
        print("\n  调用:")
        for c in sorted(set(calls)):
            print(f"    0x{c:08X}  {syms.get(c, '?')[:80]}")


if __name__ == "__main__":
    main()
