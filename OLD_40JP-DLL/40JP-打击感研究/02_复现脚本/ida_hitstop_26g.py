# -*- coding: utf-8 -*-
"""Round 26g: sub_4049C0 帧内插值器 + sub_493120（新帧激活回调）"""
import ida_auto, ida_hexrays, idc
ida_auto.auto_wait()
def dec(ea, tag, maxlen=4000):
    print("")
    print("### DECOMPILE %08X (%s)" % (ea, tag))
    print("=" * 60)
    try:
        print(str(ida_hexrays.decompile(ea))[:maxlen])
    except Exception as e:
        print("  failed: %r" % e)
dec(0x4049C0, "帧内插值器 lerp/rate")
dec(0x493120, "新帧激活回调（sub_493400 内）")
ida_auto.auto_wait()
idc.qexit(0)
