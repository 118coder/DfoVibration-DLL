# -*- coding: utf-8 -*-
"""Round 21: 属性标签存储解析器 + 怪物基础参数表加载器
A. 标签簇代码引用全景: [stuck]0x6FAAE8 [lift up]0x6FAB20 [push aside]0x6FAB2C
   [hit recovery]0x6FAC1C [stuck resistance]0x6FACDC [hit wav 无] —— 每标签全代码 xref
B. 找到存储解析器后反编译（取最大函数）
C. MonsterBaseParameter.tbl@0x6FC650 / WarRoom...@0x6FC610 字符串 xref → 加载器反编译
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

def dec(ea, tag, maxlen=None):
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

tags = ((0x6FAAE8, "[stuck]"), (0x6FAB20, "[lift up]"), (0x6FAB2C, "[push aside]"),
        (0x6FAC1C, "[hit recovery]"), (0x6FACDC, "[stuck resistance]"),
        (0x6FAB08, "[physical critical hit]"))
funcs = {}
P("### A. 标签代码引用全景")
for ea, name in tags:
    P("  --- %s @ %08X ---" % (name, ea))
    for x in idautils.XrefsTo(ea):
        f2 = ida_funcs.get_func(x.frm)
        fs = f2.start_ea if f2 else 0
        if 0x401000 <= fs < 0x6C1000:
            P("    %08X in %08X" % (x.frm, fs))
            funcs[fs] = funcs.get(fs, 0) + 1
        else:
            P("    %08X in ?(数据区)" % x.frm)

P("")
P("### B. 引用最多的函数（存储解析器候选）")
for fs, n in sorted(funcs.items(), key=lambda kv: -kv[1])[:4]:
    P("  %08X  引用 %d 个标签" % (fs, n))
for fs, n in sorted(funcs.items(), key=lambda kv: -kv[1])[:2]:
    dec(fs, "存储解析器候选（引用 %d）" % n, maxlen=12000)

P("")
P("### C. 怪物基础参数表加载器")
for ea, name in ((0x6FC650, "MonsterBaseParameter.tbl"), (0x6FC610, "WarRoomMonsterBaseParameter.tbl")):
    P("  --- %s @ %08X ---" % (name, ea))
    for x in idautils.XrefsTo(ea):
        f2 = ida_funcs.get_func(x.frm)
        if f2:
            P("    %08X in %08X" % (x.frm, f2.start_ea))
            if 0x401000 <= f2.start_ea < 0x6C1000:
                dec(f2.start_ea, "%s 加载器" % name, maxlen=9000)

ida_auto.auto_wait()
idc.qexit(0)
