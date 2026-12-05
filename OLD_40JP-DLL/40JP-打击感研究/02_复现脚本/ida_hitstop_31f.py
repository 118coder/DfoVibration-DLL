# -*- coding: utf-8 -*-
"""Round 31f: 受击盒开关的战斗区调用者定性"""
import ida_auto, ida_hexrays, idc
ida_auto.auto_wait()
def dec(ea, tag, maxlen=5000):
    print("")
    print("### DECOMPILE %08X (%s)" % (ea, tag))
    print("=" * 60)
    try:
        print(str(ida_hexrays.decompile(ea))[:maxlen])
    except Exception as e:
        print("  failed: %r" % e)
dec(0x4E4430, "A. sub_4E4430（受击区盒开关）")
dec(0x4E73B0, "B. sub_4E73B0（反应状态机旁）")
dec(0x4C2C70, "C. sub_4C2C70（tick 区，双调用点）")
ida_auto.auto_wait()
idc.qexit(0)
