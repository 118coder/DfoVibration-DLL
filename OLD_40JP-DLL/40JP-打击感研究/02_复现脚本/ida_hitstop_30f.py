# -*- coding: utf-8 -*-
"""Round 30f: sub_502F00 [command] 段全文（大窗口）"""
import ida_auto, ida_hexrays, idc
ida_auto.auto_wait()
s = str(ida_hexrays.decompile(0x502F00))
print("### sub_502F00 全文（%d 字符）" % len(s))
print(s[:40000])
ida_auto.auto_wait()
idc.qexit(0)
