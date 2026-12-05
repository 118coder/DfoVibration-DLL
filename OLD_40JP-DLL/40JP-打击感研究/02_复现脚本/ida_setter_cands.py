# -*- coding: utf-8 -*-
"""为差分探针生成候选：函数内同时存在 mov [reg+disp], reg 与 mov [reg+disp+4], reg
（=「把两个参数写进 this 相邻字段」的 setter 形状，ACT1/ACT4 震屏即此形）。
按调用点数降序输出，并附前几条指令，供最终挑选。"""
import struct
import ida_auto, ida_funcs, ida_bytes, idc, idautils

ida_auto.auto_wait()
lo, hi = 0x401000, 0x6C1000
TXT = ida_bytes.get_bytes(lo, hi - lo) or b""

# 收集每个函数的 [reg+disp32] 写偏移
disp_by_func = {}
st = 0
while True:
    k = TXT.find(b'\x89', st)
    if k < 0:
        break
    st = k + 1
    if k + 6 > len(TXT):
        break
    m = TXT[k+1]
    if (m & 0xC0) != 0x80:      # mod=10 -> [reg+disp32]
        continue
    disp = struct.unpack_from('<I', TXT, k+2)[0]
    if disp > 0x2000:
        continue
    f = ida_funcs.get_func(lo + k)
    if f:
        disp_by_func.setdefault(f.start_ea, set()).add(disp)

rows = []
for fs, disps in disp_by_func.items():
    f = ida_funcs.get_func(fs)
    size = f.end_ea - f.start_ea
    if size < 20 or size > 700:
        continue
    pairs = [d for d in disps if (d + 4) in disps]
    if not pairs:
        continue
    n = len([x for x in idautils.XrefsTo(fs) if 0x401000 <= x.frm < 0x6C1000])
    if n < 5:
        continue
    rows.append((n, fs, size, sorted(pairs)[:4]))

rows.sort(reverse=True)
print("### setter 形状候选（含 disp / disp+4 双写），共 %d" % len(rows))
for n, fs, size, pairs in rows[:60]:
    eb = (ida_bytes.get_bytes(fs, 10) or b'').hex(' ')
    print("  n=%-4d %08X size=%-4d pairs=%s  %s" % (
        n, fs, size, ["0x%X" % p for p in pairs], eb))

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\setter_cands.txt", "w", encoding="utf-8").write(
    "\n".join("%d %08X %d %s" % (n, fs, size, ",".join("%X" % p for p in pairs))
              for n, fs, size, pairs in rows))
idc.qexit(0)
