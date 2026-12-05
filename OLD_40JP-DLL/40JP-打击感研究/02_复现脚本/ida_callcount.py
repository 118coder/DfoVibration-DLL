# -*- coding: utf-8 -*-
"""列出「代码调用点数 40..260」的函数（镜头震动在 ACT1/ACT4 有 68/99 个调用点）。
输出入口字节/大小/前几条指令，供挑选探针候选。"""
import ida_auto, ida_funcs, ida_bytes, idc, idautils
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

ida_auto.auto_wait()
md = Cs(CS_ARCH_X86, CS_MODE_32)
rows = []
for ea in idautils.Functions():
    f = ida_funcs.get_func(ea)
    if not f:
        continue
    size = f.end_ea - f.start_ea
    if size < 12 or size > 800:
        continue
    n = 0
    for x in idautils.XrefsTo(ea):
        if x.type in (16, 17) or (0x401000 <= x.frm < 0x6C1000):   # code refs
            if 0x401000 <= x.frm < 0x6C1000:
                n += 1
    if 40 <= n <= 260:
        eb = ida_bytes.get_bytes(ea, 12) or b''
        ins = []
        for i in md.disasm(eb, ea):
            ins.append("%s %s" % (i.mnemonic, i.op_str))
            if len(ins) >= 3:
                break
        rows.append((n, ea, size, eb.hex(' '), " ; ".join(ins)))
rows.sort(reverse=True)
print("### 代码调用点数 40..260 的函数（共 %d 个，按调用点数降序）" % len(rows))
for n, ea, size, eb, ins in rows[:60]:
    print("  n=%-4d %08X size=%-4d %s | %s" % (n, ea, size, eb, ins))
open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\callcount_funcs.txt", "w", encoding="utf-8").write(
    "\n".join("n=%d %08X size=%d %s | %s" % r for r in rows))
idc.qexit(0)
