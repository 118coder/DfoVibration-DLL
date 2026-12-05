"""Find callers by raw byte pattern (robust against linear-sweep desync).

Scans every `E8 rel32` in .text and resolves the target arithmetically, and also
finds immediate references to arbitrary 32-bit constants such as vtables.
"""
from __future__ import annotations
import struct, sys

sys.path.insert(0, __file__.rsplit("\\", 1)[0])
from pe_disasm import PE

PATH = r"<USERPROFILE>\Desktop\DNF一键包\client\nengine.dll"


def text_of(pe):
    name, sva, ssize, rawptr, rawsize = [s for s in pe.sections if s[0] == ".text"][0]
    return pe.data[rawptr:rawptr + rawsize], pe.image_base + sva


def callers(pe, target):
    code, base = text_of(pe)
    out = []
    i = 0
    n = len(code) - 5
    while i < n:
        if code[i] == 0xE8:
            rel = struct.unpack_from("<i", code, i + 1)[0]
            dst = base + i + 5 + rel
            if dst == target:
                out.append(base + i)
        i += 1
    return out


def imm_refs(pe, value):
    """Any 4-byte little-endian occurrence of `value` inside .text."""
    code, base = text_of(pe)
    pat = struct.pack("<I", value)
    out = []
    i = 0
    while True:
        j = code.find(pat, i)
        if j < 0:
            break
        out.append(base + j)
        i = j + 1
    return out


def main():
    pe = PE(PATH)
    print(f"image base 0x{pe.image_base:08X}")
    targets = sys.argv[1:] or ["0x100028f0", "0x10002830"]
    for t in targets:
        va = int(t, 16)
        c = callers(pe, va)
        print(f"\ncall -> 0x{va:08X}: {len(c)} site(s) {[hex(x) for x in c[:8]]}")
        im = imm_refs(pe, va)
        print(f"  imm 4-byte refs: {len(im)} {[hex(x) for x in im[:8]]}")
    for vt in (0x10066844, 0x10066840, 0x1006683C):
        r = imm_refs(pe, vt)
        print(f"\nvtable 0x{vt:08X}: {len(r)} imm ref(s) {[hex(x) for x in r[:10]]}")


if __name__ == "__main__":
    main()
