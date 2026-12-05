# -*- coding: utf-8 -*-
"""Round 30i: 全局输入采样器 + 匹配器候选"""
import ida_auto, ida_hexrays, idc
ida_auto.auto_wait()
def dec(ea, tag, maxlen=6000):
    print("")
    print("### DECOMPILE %08X (%s)" % (ea, tag))
    print("=" * 60)
    try:
        print(str(ida_hexrays.decompile(ea))[:maxlen])
    except Exception as e:
        print("  failed: %r" % e)
dec(0x433690, "A. sub_433690 全局输入采样器")
dec(0x46BD70, "B1. sub_46BD70 边沿检测集群调用者")
dec(0x46D4A0, "B2. sub_46D4A0 匹配器候选(2504B)", maxlen=3500)
dec(0x46F990, "B3. sub_46F990 匹配器候选(2430B)", maxlen=3500)
ida_auto.auto_wait()
idc.qexit(0)
