# -*- coding: utf-8 -*-
"""Round 30b: 指令系统（输入→技能的匹配链）
A. [command]@0x6CB9DB / [commands]@0x6CB9E5 / [command enable]@0x6CB8B9 解析器 xref
B. GetAsyncKeyState 调用者 sub_415660 / sub_4160F0 反编译（输入轮询层）
C. 指令匹配器：技能对象里存指令序列的字段 + 逐帧按键匹配函数
"""
import ida_auto, ida_funcs, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

def dec(ea, tag, maxlen=7000):
    P("")
    P("### DECOMPILE %08X (%s)" % (ea, tag))
    P("=" * 60)
    try:
        cf = ida_hexrays.decompile(ea)
        s = str(cf)
        if maxlen and len(s) > maxlen:
            s = s[:maxlen] + "\n... [截断 %d 字符]" % (len(s) - maxlen)
        P(s)
    except Exception as e:
        P("  decompile failed: %r" % e)

P("### A. [command] 簇 xref")
for ea in (0x6CB8B9, 0x6CB8CD, 0x6CB9DB, 0x6CB9E5, 0x6FC0AD):
    s = idc.get_strlit_contents(ea, -1, 0)
    P("  %08X %s" % (ea, s))
    for x in idautils.XrefsTo(ea):
        f = ida_funcs.get_func(x.frm)
        P("    xref %08X in %s" % (x.frm, ('%08X' % f.start_ea) if f else '?'))

dec(0x415660, "B1. sub_415660 GetAsyncKeyState 轮询", maxlen=5000)
dec(0x4160F0, "B2. sub_4160F0 GetAsyncKeyState 轮询2", maxlen=5000)

ida_auto.auto_wait()
idc.qexit(0)
