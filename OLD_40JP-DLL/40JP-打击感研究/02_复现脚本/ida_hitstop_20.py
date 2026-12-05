# -*- coding: utf-8 -*-
"""Round 20: 六个遗留点一次收
A. vt+40（条件查询 17/273/529）槽位 + 反编译 —— 条件码真身
B. sub_4D71B0 内两个 rand 站点上下文（0x4D762A / 0x4D76A6 各前后 25 行）
C. sub_43B5A0（stats 加成读取器）反编译
D. [stuck resistance]@0x6FACDC 字符串引用站点 → 找存储解析器
E. sub_4D2D60（工厂）调用者 + 0x5A0 对象存储字段
F. sub_4AECE0（恢复 tick 大状态转换）反编译 —— 起身/无敌
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

VT = 0x6CC7CC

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

def diswin(ea, before, after, tag):
    P("")
    P("### DISASM %s（%08X 前后）" % (tag, ea))
    cur = ea - before
    end = ea + after
    while cur < end:
        P("  %08X  %s" % (cur, idc.generate_disasm_line(cur, 0) or ''))
        cur = idc.next_head(cur, end)
        if cur == idc.BADADDR:
            break

t40 = ida_bytes.get_dword(VT + 40)
P("### A. vt+40 = %08X" % t40)
if 0x401000 <= t40 < 0x6C1000:
    dec(t40, "vt+40 条件查询", maxlen=6000)

diswin(0x4D762A, 90, 120, "B1. 命中主处理器 rand#1")
diswin(0x4D76A6, 90, 120, "B2. 命中主处理器 rand#2")

dec(0x43B5A0, "C. stats 加成读取器", maxlen=4000)

P("")
P("### D. [stuck resistance]@0x6FACDC 引用站点")
for x in idautils.XrefsTo(0x6FACDC):
    f2 = ida_funcs.get_func(x.frm)
    P("  %08X in %s" % (x.frm, ('%08X' % f2.start_ea) if f2 else '?'))

P("")
P("### E. sub_4D2D60 工厂调用者")
for x in idautils.XrefsTo(0x4D2D60):
    f2 = ida_funcs.get_func(x.frm)
    if f2:
        P("  %08X in %08X" % (x.frm, f2.start_ea))

dec(0x4AECE0, "F. 恢复 tick 大状态转换（起身）", maxlen=7000)

ida_auto.auto_wait()
idc.qexit(0)
