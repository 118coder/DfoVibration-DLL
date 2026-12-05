# -*- coding: utf-8 -*-
"""Round 29b: 演播层插入器 sub_4600B0 / sub_45FE80 + 攻击特效 switch 完整枚举"""
import ida_auto, ida_hexrays, idc
ida_auto.auto_wait()
def dec(ea, tag, maxlen=9000):
    print("")
    print("### DECOMPILE %08X (%s)" % (ea, tag))
    print("=" * 60)
    try:
        print(str(ida_hexrays.decompile(ea))[:maxlen])
    except Exception as e:
        print("  failed: %r" % e)
dec(0x4600B0, "A. sub_4600B0 演播层插入")
dec(0x45FE80, "B. sub_45FE80 演播层插入2")
ida_auto.auto_wait()
idc.qexit(0)
