"""Find call sites of a virtual address inside nengine.dll's .text.

Uses the export table as a rough function-boundary anchor: for each `call rel32`
targeting the requested VA, report the call address, the nearest preceding
export (the probable containing function) and a few instructions of context.
"""
from __future__ import annotations
import struct, sys
import capstone

sys.path.insert(0, __file__.rsplit("\\", 1)[0])
from pe_disasm import PE, load_exports

PATH = r"<USERPROFILE>\Desktop\DNF一键包\client\nengine.dll"


def main():
    target = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x10002830
    pe = PE(PATH)
    ex = load_exports()
    anchors = sorted(ex.values())
    text = [s for s in pe.sections if s[0] == ".text"][0]
    name, sva, ssize, rawptr, rawsize = text
    code = pe.data[rawptr:rawptr + rawsize]
    base = pe.image_base + sva

    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True
    insns = list(md.disasm(code, base))
    print(f"disassembled {len(insns):,} instructions in {name}")

    hits = []
    for i, ins in enumerate(insns):
        if ins.mnemonic != "call" or not ins.operands:
            continue
        op = ins.operands[0]
        if op.type != capstone.x86.X86_OP_IMM:
            continue
        if op.imm == target:
            hits.append(i)
    print(f"call sites targeting 0x{target:08X}: {len(hits)}")

    def nearest_export(va):
        lo, hi = 0, len(anchors) - 1
        best = None
        while lo <= hi:
            mid = (lo + hi) // 2
            if pe.image_base + anchors[mid] <= va:
                best = anchors[mid]
                lo = mid + 1
            else:
                hi = mid - 1
        for n, r in ex.items():
            if r == best:
                return n, pe.image_base + best
        return "?", pe.image_base + (best or 0)

    for i in hits[:12]:
        ins = insns[i]
        who, addr = nearest_export(ins.address)
        print(f"\n  call at 0x{ins.address:08X}   in {who} (0x{addr:08X})")
        for j in range(max(0, i - 8), min(len(insns), i + 2)):
            k = insns[j]
            mark = ">>" if j == i else "  "
            print(f"   {mark} 0x{k.address:08X}  {k.mnemonic} {k.op_str}")


if __name__ == "__main__":
    main()
