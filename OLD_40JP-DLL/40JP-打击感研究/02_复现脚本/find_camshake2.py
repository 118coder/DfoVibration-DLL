# -*- coding: utf-8 -*-
"""镜头震动汇聚点：找「调用点最后一次 push 为时长常量(150/200/300/500/1000/2000/3000)」的函数。
排除 operator new 等噪声；按调用点数排序。"""
import struct, collections
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
PATH = r"<GAME_DIR>"
data = open(PATH, 'rb').read()
pe = pefile.PE(data=data, fast_load=True); ib = pe.OPTIONAL_HEADER.ImageBase
T = next(s for s in pe.sections if s.Name.rstrip(b'\x00') == b'.text')
text = data[T.PointerToRawData:T.PointerToRawData + T.SizeOfRawData]
tva = ib + T.VirtualAddress
md = Cs(CS_ARCH_X86, CS_MODE_32)
DURS = {150, 200, 300, 350, 400, 500, 600, 700, 800, 1000, 1200, 1500, 2000, 2500, 3000, 5000}
NOISE = {0x668444}
insns = list(md.disasm(text, tva))
hist = collections.Counter(); ex = collections.defaultdict(list)
for i, ins in enumerate(insns):
    if ins.mnemonic != 'call' or not ins.op_str.startswith('0x'): continue
    tgt = int(ins.op_str, 16)
    if tgt in NOISE: continue
    # 回看：允许 push reg / mov 等, 只要求“最后一个 push 立即数”在时长集合内
    last_push_imm = None
    for j in range(i - 1, max(-1, i - 9), -1):
        p = insns[j]
        if p.mnemonic.startswith('j') or p.mnemonic.startswith('ret'): break
        if p.mnemonic == 'push':
            if p.op_str.startswith('0x'):
                last_push_imm = int(p.op_str, 16)
            break
    if last_push_imm is not None and last_push_imm in DURS:
        hist[tgt] += 1
        if len(ex[tgt]) < 5: ex[tgt].append((ins.address, last_push_imm))
print("### 候选（最后一次 push 为时长常量的调用点数 top 25）")
for tgt, n in hist.most_common(25):
    print("  %08X n=%-4d ex=%s" % (tgt, n, ["%08X:%d" % e for e in ex[tgt]]))
