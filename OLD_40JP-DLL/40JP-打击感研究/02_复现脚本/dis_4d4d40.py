# -*- coding: utf-8 -*-
"""反汇编 sub_4D4D40 入口与调用点，确认真实调用约定与参数偏移。"""
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
PATH = r"<GAME_DIR>"
data = open(PATH,'rb').read()
pe = pefile.PE(data=data, fast_load=True); ib = pe.OPTIONAL_HEADER.ImageBase
def va2off(va):
    for s in pe.sections:
        sva = ib + s.VirtualAddress
        if sva <= va < sva + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (va - sva)
md = Cs(CS_ARCH_X86, CS_MODE_32); md.detail = False

def dis(va, n, label):
    print("=== %s @%08X ===" % (label, va))
    o = va2off(va)
    for ins in md.disasm(data[o:o+n], va):
        print("  %08X  %-10s %s" % (ins.address, ins.mnemonic, ins.op_str))

dis(0x4D4D40, 40, "sub_4D4D40 entry")
print()
dis(0x4D8DF0, 0x60, "sub_4D8DF0 (caller) entry")
print()
dis(0x4D8E10, 0x30, "call site to 4D4D40")
print()
# 也看 4D4D40 里读栈参的位置
o = va2off(0x4D4D40)
print("=== 4D4D40 中含 [ebp+..] 的指令 ===")
for ins in md.disasm(data[o:o+0x250], 0x4D4D40):
    if "ebp +" in ins.op_str and ("mov" in ins.mnemonic or "cmp" in ins.mnemonic or "push" in ins.mnemonic):
        print("  %08X  %-10s %s" % (ins.address, ins.mnemonic, ins.op_str))
