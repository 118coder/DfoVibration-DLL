# -*- coding: utf-8 -*-
"""Round 15d: 大状态逐帧 tick 全文（击退/浮空/倒地物理）+ stats 读取器
A. sub_4C5250 完整反编译（不截断）——大状态 switch 的逐帧积分器
B. sub_41A5E0（stats 偏移读取器）、sub_43B5A0（加成读取器）
C. vt+672（stats 对象 getter）槽位 + 反编译
D. sub_4AFB30（sub_4C2C70 尾部转发的基类命中处理）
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

def slot(off, tag):
    v = ida_bytes.get_dword(VT + off)
    P("  +%d %-10s = %08X" % (off, tag, v))
    return v

dec(0x4C5250, "大状态逐帧 tick（完整）")

P("")
P("### B. stats 读取器")
dec(0x41A5E0, "stats 偏移读取")
dec(0x43B5A0, "加成读取")

P("")
P("### C. vt+672 槽位")
t672 = slot(672, "stats对象")
if 0x401000 <= t672 < 0x6C1000:
    dec(t672, "vt+672", maxlen=4000)

P("")
P("### D. 基类命中处理")
dec(0x4AFB30, "4C2C70 尾部转发目标", maxlen=9000)

ida_auto.auto_wait()
idc.qexit(0)
