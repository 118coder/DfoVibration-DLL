# -*- coding: utf-8 -*-
"""Round 26f: 帧索引计算器全解 —— anim 区核心四函数
- sub_493400（读 anim+148 旧值 → 写新值：elapsed→frame 映射器）
- sub_4919D0（读 anim+148）
- sub_493840 / sub_4938F0（读 anim+148 的另两名读者）
- sub_493BD0（写 -1 = 帧索引复位）
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

def dec(ea, tag, maxlen=6000):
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

dec(0x493400, "帧索引计算器（elapsed→frame）")
dec(0x4919D0, "帧索引读者")
dec(0x493840, "读者2")
dec(0x4938F0, "读者3")
dec(0x493BD0, "帧索引复位")

ida_auto.auto_wait()
idc.qexit(0)
