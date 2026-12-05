# -*- coding: utf-8 -*-
"""Round 23: 百分比属性终点 sub_41A590 + 跳过路径 sub_41C150"""
import ida_auto, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

def dec(ea, tag, maxlen=None):
    P("")
    P("### DECOMPILE %08X (%s)" % (ea, tag))
    P("=" * 60)
    try:
        cf = ida_hexrays.decompile(ea)
        s = str(cf)
        if maxlen and len(s) > maxlen:
            s = s[:maxlen] + "\n... [截断 %d 字符]" % (len(s) - maxlen)
        P(s)
    except Exception as e:
        P("  decompile failed: %r" % e)

dec(0x41A590, "百分比属性终点（内含 rand）", maxlen=7000)
dec(0x41C150, "跳过路径消费器", maxlen=4000)
dec(0x4C2020, "帧事件16 武器专用", maxlen=4000)

ida_auto.auto_wait()
idc.qexit(0)
