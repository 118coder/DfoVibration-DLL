# -*- coding: utf-8 -*-
"""按“调用点推送伤害标志位常量”定位伤害数字生成咽喉。
ACT1 定案：咽喉 = cdecl(... , 伤害值, 标志位图)，标志位 0x01/0x02/0x04/0x08/0x10/0x20。
若某函数的多个调用点分别 push 这些值 → 它就是咽喉。"""
import struct, sys, collections
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

PATH = sys.argv[1] if len(sys.argv) > 1 else r"<GAME_DIR>"
data = open(PATH, 'rb').read()
pe = pefile.PE(data=data, fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
T = next(s for s in pe.sections if s.Name.rstrip(b'\x00') == b'.text')
text = data[T.PointerToRawData:T.PointerToRawData + T.SizeOfRawData]
tva = ib + T.VirtualAddress
md = Cs(CS_ARCH_X86, CS_MODE_32); md.detail = True

FLAGS = {0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40,
         0x03, 0x05, 0x09, 0x11, 0x21, 0x06, 0x0A, 0x12, 0x22, 0x0C, 0x14, 0x24,
         0x07, 0x0F, 0x1F, 0x3F, 0x13, 0x23}
# 只统计"多个不同标志值"的调用者
insns = list(md.disasm(text, tva))
calls = collections.defaultdict(set)
counts = collections.Counter()
for i, ins in enumerate(insns):
    if ins.mnemonic != 'call' or not ins.op_str.startswith('0x'):
        continue
    tgt = int(ins.op_str, 16)
    for j in range(i - 1, max(-1, i - 7), -1):
        p = insns[j]
        if p.mnemonic in ('ret',) or p.mnemonic.startswith('j'):
            break
        if p.mnemonic == 'push' and p.op_str.startswith('0x'):
            v = int(p.op_str, 16)
            if v in FLAGS:
                calls[tgt].add(v)
                counts[tgt] += 1
                break
print("### 调用点推送伤害标志常量的目标函数（候选=咽喉）")
rank = sorted(calls.items(), key=lambda kv: (-len(kv[1]), -counts[kv[0]]))
for tgt, vals in rank[:20]:
    if len(vals) < 3:
        continue
    print("   %08X  distinctFlags=%d  sites=%d  flags=%s" % (
        tgt, len(vals), counts[tgt], sorted("%02X" % v for v in vals)))
