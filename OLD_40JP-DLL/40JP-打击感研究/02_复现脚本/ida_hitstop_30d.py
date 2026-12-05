# -*- coding: utf-8 -*-
"""Round 30d: 指令语法双解析器"""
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
dec(0x49B930, "A. sub_49B930 [commands]/[pass next command] 解析器")
dec(0x502F00, "B. sub_502F00 [command] 解析器（技能文件侧）", maxlen=10000)
ida_auto.auto_wait()
idc.qexit(0)
