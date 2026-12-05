# -*- coding: utf-8 -*-
"""Round 30e: 指令原子表 + 匹配器
A. off_790B94 12 条指令原子字符串 dump
B. sub_49B4A0 复杂指令构造器
C. 指令链匹配器：扫引用 off_790B94 或读取指令对象+16/+52 的代码
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays
ida_auto.auto_wait()
def P(s): print(s)
def dec(ea, tag, maxlen=6000):
    P("")
    P("### DECOMPILE %08X (%s)" % (ea, tag))
    P("=" * 60)
    try:
        P(str(ida_hexrays.decompile(ea))[:maxlen])
    except Exception as e:
        P("  failed: %r" % e)

P("### A. 指令原子表 off_790B94")
for i in range(12):
    ptr = ida_bytes.get_dword(0x790B94 + i * 4)
    s = idc.get_strlit_contents(ptr, -1, 0)
    P("  [%2d] %08X → %r" % (i, ptr, s))

P("")
P("### C. off_790B94 引用者（匹配器/解析器）")
for x in idautils.XrefsTo(0x790B94):
    f = ida_funcs.get_func(x.frm)
    P("  %08X in %s" % (x.frm, ('%08X' % f.start_ea) if f else '?'))

dec(0x49B4A0, "B. sub_49B4A0 复杂指令构造器")

ida_auto.auto_wait()
idc.qexit(0)
