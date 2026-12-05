# -*- coding: utf-8 -*-
"""Round 15e: 反应态 → 动画/位移桥（验证动画驱动位移假说）
A. sub_4B7430（大状态 tick 首调）
B. this+616 写者/读者: sub_42B7E0 / sub_42F250 / sub_430510 / sub_450340 / sub_4504F0
C. sub_47DC00（+616 lea）
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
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

dec(0x4B7430, "大状态 tick 首调（观察者?）", maxlen=9000)
for ea, tag in ((0x42B7E0, "+616 写者1"), (0x42F250, "+616 写者2(byte)"),
                (0x430510, "+616 读+清"), (0x450340, "+616 写者3"),
                (0x4504F0, "+616 写者4"), (0x47DC00, "+616 lea 用户")):
    dec(ea, tag, maxlen=7000)

ida_auto.auto_wait()
idc.qexit(0)
