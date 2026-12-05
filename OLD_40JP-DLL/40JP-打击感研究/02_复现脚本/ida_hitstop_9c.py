# -*- coding: utf-8 -*-
"""Round 9c: 击杀特写 sub_428050 / 观察者注册候选 4D7000 4D6B10 4D4CE0 4D5C50 / 预表现子函数 49FFC0"""
import ida_auto, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

def dec(ea, tag):
    P("")
    P("### DECOMPILE %08X (%s)" % (ea, tag))
    P("=" * 60)
    try:
        cf = ida_hexrays.decompile(ea)
        P(str(cf))
    except Exception as e:
        P("  decompile failed: %r" % e)

dec(0x428050, "本地玩家击杀特写（4E4710 内 kill-blow 分支）")
dec(0x4D7000, "观察者注册候选（hit master 前邻函数）")
dec(0x4D6B10, "观察者注册候选2")
dec(0x4D4CE0, "观察者注册候选3")
dec(0x4D5C50, "观察者注册候选4")
dec(0x49FFC0, "预表现循环内调用（1,0）")

idc.qexit(0)
