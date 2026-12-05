# -*- coding: utf-8 -*-
"""Round 13b: 震动状态机全家 + Shake.ani 使用者 + SHAKE_WAVE + 相机持有者
A. 震动更新器：sub_424B40 / sub_424BB0 / sub_424C50 / sub_424EA0 / sub_41CC80 / sub_475810
B. sub_469DD0（Shake1/2.ani 使用者——疑似击杀/死亡演出）
C. sub_61F320（SHAKE_WAVE 使用者——技能自定义震动波）
D. sub_424120 的调用者（找相机对象持有者与震动另一入口 sub_424100/424A40/424A60）
"""
import ida_auto, ida_funcs, idautils, idc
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
            s = s[:maxlen] + "\n... [截断]"
        P(s)
    except Exception as e:
        P("  decompile failed: %r" % e)

dec(0x424B40, "震动更新1")
dec(0x424BB0, "震动更新2")
dec(0x424C50, "震动状态机主体（8 读 79D0C4/C8）")
dec(0x424EA0, "震动更新3")
dec(0x41CC80, "引擎层震动读者")
dec(0x475810, "技能区震动读者")
dec(0x469DD0, "Shake1/Shake2.ani 使用者（击杀/死亡演出？）")
dec(0x61F320, "SHAKE_WAVE 使用者")
dec(0x424100, "震动邻函数（23B×6 调用）")
dec(0x424A40, "震动邻函数（30B×20 调用）")
dec(0x424A60, "震动邻函数（75B）")
dec(0x424170, "震动邻函数（108B）")

P("")
P("### sub_424120 调用者（相机对象持有者）")
for x in idautils.XrefsTo(0x424120):
    f2 = ida_funcs.get_func(x.frm)
    P("    %08X in %s" % (x.frm, ('%08X' % f2.start_ea) if f2 else '?'))

P("")
P("### sub_424AB0 调用者")
for x in idautils.XrefsTo(0x424AB0):
    f2 = ida_funcs.get_func(x.frm)
    P("    %08X in %s" % (x.frm, ('%08X' % f2.start_ea) if f2 else '?'))

idc.qexit(0)
