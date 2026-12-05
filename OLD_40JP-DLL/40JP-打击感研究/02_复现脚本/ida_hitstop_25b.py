# -*- coding: utf-8 -*-
"""Round 25b: 候选枚举器 sub_45EC70（扫掠协调者）"""
import ida_auto, idc
import ida_hexrays
ida_auto.auto_wait()
def P(s): print(s)
P("### DECOMPILE 0045EC70（扫掠协调者——候选枚举）")
try:
    cf = ida_hexrays.decompile(0x45EC70)
    P(str(cf))
except Exception as e:
    P("  failed: %r" % e)
ida_auto.auto_wait()
idc.qexit(0)
