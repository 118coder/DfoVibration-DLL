# -*- coding: utf-8 -*-
"""Round 31c: 无敌窗口 = this+641 受击盒使能的写者
A. 写 disp 281h（字节 this+641）站点（全文本）
B. 写 disp 280h（this+640 攻击使能）对照
"""
import ida_auto, ida_funcs, idc
ida_auto.auto_wait()
def P(s): print(s)
TEXT_LO, TEXT_HI = 0x401000, 0x6C1000

for disp, tag in [('281h', "A. this+641 受击盒使能写者"), ('280h', "B. this+640 攻击盒使能写者")]:
    P("")
    P("### %s" % tag)
    cur = TEXT_LO
    n = 0
    while cur < TEXT_HI and n < 30:
        ln = (idc.generate_disasm_line(cur, 0) or '').strip()
        if ln.startswith('mov') and ('+' + disp) in ln.split(',')[0] and ',' in ln:
            f = ida_funcs.get_func(cur)
            P("  %08X in %s  %s" % (cur, ('%08X' % f.start_ea) if f else '?', ln[:66]))
            n += 1
        cur = idc.next_head(cur, TEXT_HI)
        if cur == idc.BADADDR:
            break
    P("  共 %d" % n)

ida_auto.auto_wait()
idc.qexit(0)
