# -*- coding: utf-8 -*-
"""Round 32f: 粒子物理更新器 sub_50E060 + sub_50C290"""
import ida_auto, ida_hexrays, idc
ida_auto.auto_wait()
def dec(ea, tag, maxlen=10000):
    print("")
    print("### DECOMPILE %08X (%s)" % (ea, tag))
    print("=" * 60)
    try:
        print(str(ida_hexrays.decompile(ea))[:maxlen])
    except Exception as e:
        print("  failed: %r" % e)
dec(0x50E060, "A. sub_50E060 粒子物理更新器候选")
dec(0x50C290, "B. sub_50C290（+44h 字写入）", maxlen=6000)
ida_auto.auto_wait()
idc.qexit(0)
