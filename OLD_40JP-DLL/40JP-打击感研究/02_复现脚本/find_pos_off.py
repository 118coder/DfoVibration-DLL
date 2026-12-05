# -*- coding: utf-8 -*-
"""在 .text 中找「以玩家对象指针(0x8F7C04)为基址读 float」的偏移 —— 坐标字段候选。"""
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
PATH = r"<GAME_DIR>"
data = open(PATH, 'rb').read()
pe = pefile.PE(data=data, fast_load=True); ib = pe.OPTIONAL_HEADER.ImageBase
T = next(s for s in pe.sections if s.Name.rstrip(b'\x00') == b'.text')
text = data[T.PointerToRawData:T.PointerToRawData + T.SizeOfRawData]
tva = ib + T.VirtualAddress
md = Cs(CS_ARCH_X86, CS_MODE_32); md.detail = True

pat = struct.pack('<I', 0x008F7C04)
hits = []
st = 0
while True:
    k = text.find(pat, st)
    if k < 0: break
    st = k + 1
    hits.append(k)
print("引用 0x8F7C04 的立即数位置数:", len(hits))

# 对每个引用点，反汇编前后窗口，收集 fld/fstp [reg+disp]
from collections import Counter
disp = Counter()
ctx = []
for k in hits:
    va = tva + k
    start = max(0, k - 8)
    for ins in md.disasm(text[start:k+64], tva + start):
        if ins.address < va - 8: continue
        if ins.address > va + 64: break
        if ins.mnemonic in ('fld', 'fst', 'fstp', 'movss', 'mov') and '[' in ins.op_str and '+' in ins.op_str:
            # 解析 disp
            try:
                op = ins.op_str
                disp_part = op.split('+')[1].split(']')[0].strip()
                d = int(disp_part, 16)
            except Exception:
                continue
            if ins.mnemonic.startswith('f') or 'ss' in ins.mnemonic:
                disp[d] += 1
                if len(ctx) < 60:
                    ctx.append((hex(va), ins.address, ins.mnemonic, ins.op_str))
print("按偏移计数(前 30):")
for d, n in disp.most_common(30):
    print("   +0x%03X  n=%d" % (d, n))
print()
print("样例:")
for c in ctx[:40]:
    print("   ref@%s  %08X  %-6s %s" % c)
