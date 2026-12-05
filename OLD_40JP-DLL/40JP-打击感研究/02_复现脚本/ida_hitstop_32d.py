# -*- coding: utf-8 -*-
"""Round 32d: .ptl 词汇表（三个 [gravity] 解析器之一）"""
import ida_auto, ida_hexrays, idc
ida_auto.auto_wait()
s = str(ida_hexrays.decompile(0x500B30))
print("### sub_500B30 全文（%d 字符）" % len(s))
print(s[:30000])
ida_auto.auto_wait()
idc.qexit(0)
