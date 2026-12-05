# -*- coding: utf-8 -*-
"""Round 32l: 发射器 tick + 粒子生成主逻辑"""
import ida_auto, ida_hexrays, idc
ida_auto.auto_wait()
def dec(ea, tag, maxlen=12000):
    print("")
    print("### DECOMPILE %08X (%s)" % (ea, tag))
    print("=" * 60)
    try:
        print(str(ida_hexrays.decompile(ea))[:maxlen])
    except Exception as e:
        print("  failed: %r" % e)
dec(0x490D70, "A. sub_490D70 发射器 tick 候选(812B)")
dec(0x490460, "B. sub_490460 主方法(1054B)", maxlen=9000)
ida_auto.auto_wait()
idc.qexit(0)
