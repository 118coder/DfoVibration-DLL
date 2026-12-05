# -*- coding: utf-8 -*-
"""Round 31d: 受击盒使能三写点定性（无敌开关）"""
import ida_auto, ida_funcs, idautils, idc
import ida_hexrays
ida_auto.auto_wait()
def P(s): print(s)
def dec(ea, tag, maxlen=4000):
    P("")
    P("### DECOMPILE %08X (%s)" % (ea, tag))
    P("=" * 60)
    try:
        P(str(ida_hexrays.decompile(ea))[:maxlen])
    except Exception as e:
        P("  failed: %r" % e)

def callers(ea, tag):
    P("")
    P("### %s %08X 调用者" % (tag, ea))
    for x in idautils.XrefsTo(ea):
        if 0x401000 <= x.frm < 0x6C1000:
            f = ida_funcs.get_func(x.frm)
            P("  %08X in %s" % (x.frm, ('%08X' % f.start_ea) if f else '?'))

dec(0x4E7160, "A. sub_4E7160 双盒使能")
dec(0x4A2D70, "B1. sub_4A2D70 setter")
dec(0x4A4560, "B2. sub_4A4560 setter")
callers(0x4A2D70, "C1.")
callers(0x4A4560, "C2.")
ida_auto.auto_wait()
idc.qexit(0)
