# -*- coding: utf-8 -*-
"""按“调用点立即数”找镜头震动汇聚点：技能震屏的调用点普遍传 150/200/300/500/1000/2000/3000。"""
import struct, sys, collections
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

PATH = sys.argv[1] if len(sys.argv) > 1 else r"<GAME_DIR>"
data = open(PATH, 'rb').read()
pe = pefile.PE(data=data, fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.Name.rstrip(b'\x00').decode('latin1'), s.VirtualAddress, s.Misc_VirtualSize,
         s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
T = next(s for s in secs if s[0] == '.text')
text = data[T[3]:T[3]+T[4]]; tva = ib + T[1]
md = Cs(CS_ARCH_X86, CS_MODE_32); md.detail = True

DURS = {150, 200, 300, 500, 1000, 2000, 3000}
hist = collections.Counter()
examples = collections.defaultdict(list)
insns = list(md.disasm(text, tva))
for i, ins in enumerate(insns):
    if ins.mnemonic != 'call' or not ins.op_str.startswith('0x'):
        continue
    tgt = int(ins.op_str, 16)
    # 回看最多 8 条指令，收集 push imm 值
    imms = []
    for j in range(i - 1, max(-1, i - 9), -1):
        p = insns[j]
        if p.mnemonic == 'push' and p.op_str.startswith('0x'):
            v = int(p.op_str, 16)
            imms.append(v)
        if p.mnemonic.startswith('ret') or p.mnemonic.startswith('j'):
            break
    hit = [v for v in imms if v in DURS]
    if len(hit) >= 1:
        hist[tgt] += 1
        if len(examples[tgt]) < 6:
            examples[tgt].append((ins.address, imms[:5]))
print("### 候选汇聚点(收到时长常量的 call 数)")
for tgt, n in hist.most_common(25):
    print("  %08X  n=%d  ex=%s" % (tgt, n, ["%08X%s" % (a, im) for a, im in examples[tgt][:3]]))

print()
print("### 检查 0x49A320 是否被时长常量调用:", hist.get(0x49A320, 0))
print("### 检查已知 camshake 候选们的计数")
for c in [0x422670,0x42F160,0x4372E0,0x48F700,0x492030,0x49A320,0x4ECFE0,0x4F50F0,0x528140,0x528390,0x591450,0x592920]:
    print("   %08X n=%d" % (c, hist.get(c, 0)))

# 直接找写 [reg+0x11C]/[reg+0x120] 的函数
print()
print("### 写 [reg+0x11C] / [reg+0x120] 的位置 (89 9? 1C 01 00 00 / 89 8? 1C 01 00 00 ...)")
for pat in (b'\x1c\x01\x00\x00', b'\x20\x01\x00\x00'):
    hits = []
    st = 0
    while True:
        k = text.find(pat, st)
        if k < 0: break
        st = k + 1
        if k >= 2 and text[k-2] == 0x89:   # mov [reg+disp], reg
            hits.append(tva + k - 2)
    print("  disp bytes %s : %d 处  %s" % (pat.hex(' '), len(hits), " ".join("%08X" % h for h in hits[:20])))
