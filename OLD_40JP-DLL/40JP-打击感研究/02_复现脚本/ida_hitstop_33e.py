# -*- coding: utf-8 -*-
"""Round 33e: D3D init + 封装层 + 效果应用器候选"""
import ida_auto, ida_hexrays, idc
ida_auto.auto_wait()
def dec(ea, tag, maxlen=7000):
    print("")
    print("### DECOMPILE %08X (%s)" % (ea, tag))
    print("=" * 60)
    try:
        print(str(ida_hexrays.decompile(ea))[:maxlen])
    except Exception as e:
        print("  failed: %r" % e)
dec(0x40A130, "A. sub_40A130 D3D 初始化")
dec(0x67BAC4, "B. sub_67BAC4 D3D 薄包装(10 调用者)")
dec(0x4290D0, "C. sub_4290D0 效果应用器候选(7处+28h)", maxlen=8000)
ida_auto.auto_wait()
idc.qexit(0)
