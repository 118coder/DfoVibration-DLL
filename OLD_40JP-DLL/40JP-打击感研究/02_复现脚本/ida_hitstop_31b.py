# -*- coding: utf-8 -*-
"""Round 31b: avoided 引用 + 死亡分支"""
import ida_auto, ida_funcs, idautils, idc
import ida_hexrays
ida_auto.auto_wait()
def P(s): print(s)
P("### A. 'avoided'@0x74559E 引用")
# 串头回溯
start = 0x74559E
while start > 0x6C1000 and ida_bytes.get_byte(start-1) != 0 if False else False:
    pass
import ida_bytes as ib
while start > 0x6C1000:
    if ib.get_byte(start - 1) == 0:
        break
    start -= 1
P("  串头 %08X: %r" % (start, idc.get_strlit_contents(start, -1, 0)))
for x in idautils.XrefsTo(start):
    f = ida_funcs.get_func(x.frm)
    P("  xref %08X in %s" % (x.frm, ('%08X' % f.start_ea) if f else '?'))
ida_auto.auto_wait()
idc.qexit(0)
