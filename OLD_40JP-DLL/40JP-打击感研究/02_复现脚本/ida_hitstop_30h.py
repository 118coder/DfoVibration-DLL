# -*- coding: utf-8 -*-
"""Round 30h: 指令匹配器定位
A. sub_4160F0 / sub_415660 调用者（输入 tick 链）
B. 同函数读 disp C8h(+200) 与 disp E8h(+232) —— 指令匹配器特征
C. sub_40B140 DINPUT8 初始化定性
"""
import ida_auto, ida_funcs, idautils, idc
import ida_hexrays
ida_auto.auto_wait()
def P(s): print(s)
TEXT_LO, TEXT_HI = 0x401000, 0x6C1000

def callers(ea, tag):
    P("")
    P("### %s %08X 调用者" % (tag, ea))
    for x in idautils.XrefsTo(ea):
        if TEXT_LO <= x.frm < TEXT_HI:
            f = ida_funcs.get_func(x.frm)
            P("  %08X in %s" % (x.frm, ('%08X' % f.start_ea) if f else '?'))

callers(0x4160F0, "A1. sub_4160F0 键盘轮询")
callers(0x415660, "A2. sub_415660 边沿检测")

P("")
P("### B. 同函数读 +0C8h 与 +0E8h（指令匹配器特征）")
cur = TEXT_LO
hits = set()
while cur < TEXT_HI:
    ln = (idc.generate_disasm_line(cur, 0) or '').strip()
    if ('+0C8h]' in ln) and ln.split()[0] in ('mov', 'cmp', 'push', 'lea', 'call'):
        f = ida_funcs.get_func(cur)
        if f:
            c3 = f.start_ea
            has_e8 = False
            while c3 < f.end_ea:
                l3 = (idc.generate_disasm_line(c3, 0) or '')
                if '+0E8h]' in l3:
                    has_e8 = True
                    break
                c3 = idc.next_head(c3, f.end_ea)
                if c3 == idc.BADADDR:
                    break
            if has_e8 and f.start_ea not in hits:
                hits.add(f.start_ea)
                P("  函数 %08X (size %d)" % (f.start_ea, f.end_ea - f.start_ea))
    cur = idc.next_head(cur, TEXT_HI)
    if cur == idc.BADADDR:
        break

ida_auto.auto_wait()
idc.qexit(0)
