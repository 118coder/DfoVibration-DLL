# -*- coding: utf-8 -*-
"""精确追踪：mov reg,[0x8F7C04] 之后，该 reg 上的 fld/fstp [reg+disp] 偏移。"""
import struct, re
from collections import Counter
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
PATH = r"<GAME_DIR>"
data = open(PATH, 'rb').read()
pe = pefile.PE(data=data, fast_load=True); ib = pe.OPTIONAL_HEADER.ImageBase
T = next(s for s in pe.sections if s.Name.rstrip(b'\x00') == b'.text')
text = data[T.PointerToRawData:T.PointerToRawData + T.SizeOfRawData]
tva = ib + T.VirtualAddress
md = Cs(CS_ARCH_X86, CS_MODE_32); md.detail = True

REG = {0:'eax',1:'ecx',2:'edx',3:'ebx',5:'ebp',6:'esi',7:'edi'}
# mov r32, [0x8F7C04] = 8B <modrm> 04 7C 8F 00 ; modrm mod=00 reg=r/m=101
imm = struct.pack('<I', 0x008F7C04)
starts = []
st = 0
while True:
    k = text.find(imm, st)
    if k < 0: break
    st = k + 1
    # 期望前面两字节 = 8B <modrm: mod00 rm101 reg=?>
    if k >= 2 and text[k-2] == 0x8B and (text[k-1] & 0xC7) == 0x05:
        reg = (text[k-1] >> 3) & 7
        starts.append((k-2, REG.get(reg, '?')))
print("mov reg,[0x8F7C04] 精确引用数:", len(starts))

disp = Counter()
samples = []
for off, reg in starts:
    va = tva + off
    window = text[off:off+80]
    for ins in md.disasm(window, va):
        if ins.address == va + 0: pass
        # reg 被覆盖则停止
        if ins.mnemonic.startswith('mov') and ins.op_str.startswith(reg + ',') and '[' not in ins.op_str:
            break
        if ins.mnemonic in ('fld', 'fst', 'fstp') and ins.op_str.startswith('dword ptr [') and reg in ins.op_str:
            try:
                d = int(ins.op_str.split(reg + ' + ')[1].rstrip(']'), 16)
            except Exception:
                continue
            disp[d] += 1
            if len(samples) < 40:
                samples.append((reg, hex(va), ins.address, ins.mnemonic, ins.op_str))
print("偏移计数:")
for d, n in disp.most_common(25):
    print("   +0x%03X n=%d" % (d, n))
print("样例:")
for s in samples[:30]:
    print("   reg=%s  mov@%s  %08X %-5s %s" % s)
