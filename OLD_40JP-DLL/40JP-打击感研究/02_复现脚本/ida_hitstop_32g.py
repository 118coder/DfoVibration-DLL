# -*- coding: utf-8 -*-
"""Round 32g: 粒子/发射器 wrapper 类定位 + sin/cos 运行时用户"""
import ida_auto, ida_funcs, idautils, idc
import ida_hexrays
ida_auto.auto_wait()
def P(s): print(s)

for target, tag in [(0x4902F0, "A. sub_4902F0 发射器创建"), (0x529D20, "B. sub_529D20 粒子创建")]:
    P("")
    P("### %s 调用者" % tag)
    for x in idautils.XrefsTo(target):
        if 0x401000 <= x.frm < 0x6C1000:
            f = ida_funcs.get_func(x.frm)
            P("  %08X in %s" % (x.frm, ('%08X' % f.start_ea) if f else '?'))

# C. sin/cos 导入的运行时用户（粒子 sin/cos 移动的执行者）
P("")
P("### C. sin/cos 导入用户（0x4F0000-0x520000）")
for name in ("sin", "cos", "_sin", "_cos"):
    ea = idc.get_name_ea_simple(name)
    if ea != idc.BADADDR:
        P("  %s @ %08X" % (name, ea))
        for x in idautils.XrefsTo(ea):
            if 0x4F0000 <= x.frm < 0x520000:
                f = ida_funcs.get_func(x.frm)
                P("    xref %08X in %s" % (x.frm, ('%08X' % f.start_ea) if f else '?'))
        break
ida_auto.auto_wait()
idc.qexit(0)
