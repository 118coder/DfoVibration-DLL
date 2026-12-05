"""Extract printable strings from a PE and find code that references them.

Ghidra's string inventory is unavailable on this host, so we do it directly:
scan the image for printable ASCII runs, then sweep .text for instructions whose
immediate/displacement equals a string's virtual address.
"""
from __future__ import annotations
import os
import re, struct, sys

sys.path.insert(0, __file__.rsplit("\\", 1)[0])
import capstone
from pe_disasm import PE

PATH = os.environ.get(
    "PE_TARGET",
    r"<USERPROFILE>\Desktop\DNF一键包\client\nengine.dll")
MIN_LEN = 5


def strings(pe):
    out = []
    for name, sva, ssize, rawptr, rawsize in pe.sections:
        blob = pe.data[rawptr:rawptr + rawsize]
        for m in re.finditer(rb"[\x20-\x7e]{%d,}" % MIN_LEN, blob):
            out.append((pe.image_base + sva + m.start(), m.group().decode("ascii")))
    return out


def main():
    pe = PE(PATH)
    items = strings(pe)
    print(f"strings: {len(items):,}")
    if len(sys.argv) > 1 and sys.argv[1] == "list":
        pat = re.compile(sys.argv[2] if len(sys.argv) > 2 else ".", re.I)
        for va, s in items:
            if pat.search(s):
                print(f"  0x{va:08X}  {s}")
        return

    # pick candidates worth cross-referencing
    pat = re.compile(r"(?i)(\.ani|\.act|animation|imagepack|\.img\b|frames?)")
    cands = [(va, s) for va, s in items if pat.search(s)]
    print(f"candidate strings: {len(cands)}")
    for va, s in cands[:40]:
        print(f"  0x{va:08X}  {s}")

    name, sva, ssize, rawptr, rawsize = [x for x in pe.sections if x[0] == ".text"][0]
    code = pe.data[rawptr:rawptr + rawsize]
    base = pe.image_base + sva
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True
    wanted = {va: s for va, s in cands}
    hits = {}
    for ins in md.disasm(code, base):
        for op in ins.operands:
            v = None
            if op.type == capstone.x86.X86_OP_IMM:
                v = op.imm
            elif op.type == capstone.x86.X86_OP_MEM and op.mem.base == 0:
                v = op.mem.disp
            if v in wanted:
                hits.setdefault(v, []).append(ins.address)
    print(f"\nstrings referenced from code: {len(hits)}")
    for va, addrs in list(hits.items())[:40]:
        print(f"  0x{va:08X} {wanted[va]!r}  <- {[hex(a) for a in addrs[:4]]}")


if __name__ == "__main__":
    main()
