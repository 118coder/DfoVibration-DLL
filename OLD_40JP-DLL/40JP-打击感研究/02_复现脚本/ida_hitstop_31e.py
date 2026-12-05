# -*- coding: utf-8 -*-
"""Round 31e: vt+604（受击盒使能设置槽）调用点 = 无敌触发者"""
import ida_auto, ida_funcs, idc
ida_auto.auto_wait()
def P(s): print(s)
TEXT_LO, TEXT_HI = 0x401000, 0x6C1000

P("### call [reg+25Ch]（vt+604 受击盒使能）调用点")
cur = TEXT_LO
n = 0
while cur < TEXT_HI and n < 30:
    ln = (idc.generate_disasm_line(cur, 0) or '').strip()
    if ln.startswith('call') and '25Ch]' in ln:
        f = ida_funcs.get_func(cur)
        # 前一条找 push 的值
        c2 = idc.prev_head(cur, TEXT_LO)
        prev = (idc.generate_disasm_line(c2, 0) or '').strip() if c2 != idc.BADADDR else ''
        P("  %08X in %s  | prev: %s" % (cur, ('%08X' % f.start_ea) if f else '?', prev[:46]))
        n += 1
    cur = idc.next_head(cur, TEXT_HI)
    if cur == idc.BADADDR:
        break
P("共 %d" % n)
ida_auto.auto_wait()
idc.qexit(0)
