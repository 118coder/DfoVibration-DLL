# -*- coding: utf-8 -*-
"""第二轮：RTTI 类名、候选函数入口反汇编、HK_STYLE 区域字节。"""
import re, struct, sys
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

PATH = sys.argv[1] if len(sys.argv) > 1 else r"<GAME_DIR>"
data = open(PATH, 'rb').read()
pe = pefile.PE(data=data, fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.Name.rstrip(b'\x00').decode('latin1'), s.VirtualAddress, s.Misc_VirtualSize,
         s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
def va2off(va):
    rva = va - ib
    for nm, sva, vs, pr, rs in secs:
        if sva <= rva < sva + max(vs, rs):
            return pr + (rva - sva)
    return None
def off2va(off):
    for nm, sva, vs, pr, rs in secs:
        if pr <= off < pr + rs:
            return ib + sva + (off - pr)
    return None
def rd(va, n):
    o = va2off(va)
    return data[o:o+n]
TEXT = next(s for s in secs if s[0] == '.text')
text = data[TEXT[3]:TEXT[3]+TEXT[4]]
text_va = ib + TEXT[1]
md = Cs(CS_ARCH_X86, CS_MODE_32); md.detail = False

print("### RTTI/类名字符串搜索")
CLASSES = ["CNRDNumberObject","IRDMonster","IRDAICharacter","CNFrenzy","CNUser",
           "Camera","CNRDActiveStatus","CNWindShaker","CNRDDamage","Damage",
           "ActiveStatus","NumberObject","Monster","Character"]
for c in CLASSES:
    b = c.encode()
    hits = [m.start() for m in re.finditer(re.escape(b), data)]
    if not hits:
        print("  %-20s : -" % c); continue
    # 只显示那些看起来是 RTTI 类名（前面是 '.' 或 0 或非字母）
    cands = []
    for i in hits:
        prev = data[i-1] if i > 0 else 0
        if prev in (0, 0x2E, 0x2F, 0x5F) or not (48<=prev<=57 or 65<=prev<=90 or 97<=prev<=122 or prev==95):
            cands.append((off2va(i), i))
    print("  %-20s : n=%d  %s" % (c, len(cands), " ".join("%08X" % v for v, _ in cands[:8])))

print()
print("### HK_STYLE 区域字节 (0x6C3960..0x6C39A0)")
o = va2off(0x6C3960)
b = data[o:o+0x40]
for k in range(0, 0x40, 16):
    print("  %08X  %s  %s" % (0x6C3960+k, b[k:k+16].hex(' '), ''.join(chr(x) if 32<=x<127 else '.' for x in b[k:k+16])))

print()
print("### 候选函数入口反汇编")
def dis(va, n=40, label=""):
    o = va2off(va)
    if o is None:
        print("  %08X  <no file>"); return
    print("  --- %08X %s ---" % (va, label))
    for ins in md.disasm(data[o:o+n], va):
        line = "    %08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str)
        print(line)
        if ins.mnemonic.startswith('ret') or ins.mnemonic in ('jmp',) and ins.op_str.startswith('0x'):
            break

dis(0x00432EA0, 48, "SENDER (15 strings funnel here)")
print()
CAMS = [0x00422670,0x0042F160,0x004372E0,0x0048F700,0x00492030,0x0049A320,0x004ECFE0,0x004F50F0,0x00528140,0x00528390,0x00591450,0x00592920]
for c in CAMS:
    dis(c, 24, "CAMSHAKE?")
    print()
print()
BRO = [0x0044C410,0x004581C0,0x004971B0,0x004E4950,0x00554510,0x0058C840,0x005BDCD0,0x00602C40,0x00678F95]
for c in BRO:
    dis(c, 24, "BROADCAST?")
    print()
