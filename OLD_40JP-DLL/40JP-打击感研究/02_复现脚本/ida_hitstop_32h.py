# -*- coding: utf-8 -*-
"""Round 32h: 发射器虚表定位 + fsin/fcos 扫描"""
import ida_auto, ida_funcs, ida_bytes, idc
ida_auto.auto_wait()
def P(s): print(s)

P("### A. 数据段扫 0x4902F0（发射器创建所在虚表）")
ea = 0x6C1000
while ea < 0x8F0000:
    if ida_bytes.get_dword(ea) == 0x4902F0:
        P("  虚表 %08X 的 +8 槽 = 4902F0（表首 %08X）" % (ea, ea - 8))
    ea += 4

P("")
P("### B. fsin/fcos 指令扫描（0x4F0000-0x515000）")
cur = 0x4F0000
while cur < 0x515000:
    ln = (idc.generate_disasm_line(cur, 0) or '').strip()
    if ln.split()[0] in ('fsin', 'fcos') if ln else False:
        f = ida_funcs.get_func(cur)
        P("  %08X in %s  %s" % (cur, ('%08X' % f.start_ea) if f else '?', ln))
    cur = idc.next_head(cur, 0x515000)
    if cur == idc.BADADDR:
        break
ida_auto.auto_wait()
idc.qexit(0)
