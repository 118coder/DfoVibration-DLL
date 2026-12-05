# -*- coding: utf-8 -*-
"""Round 22: 百分比属性聚合器 + 起身链 + 帧事件分发
A. sub_432CF0（百分比属性施加器）/ sub_442480（百分比解析）/ sub_4423D0（整数解析）反编译
B. sub_491C70（大状态转换映射）+ sub_493A60（帧启动器，已有——跳过）→ sub_491C70 反编译
C. sub_4C23A0/sub_4C2530（大状态 tick case 0 的帧事件分发器）反编译 —— 动作帧→效果桥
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

dec(0x432CF0, "A1. 百分比属性施加器", maxlen=6000)
dec(0x442480, "A2. 百分比解析", maxlen=3000)
dec(0x4423D0, "A3. 整数解析", maxlen=3000)

dec(0x491C70, "B. 大状态转换映射（起身参数）", maxlen=5000)

dec(0x4C23A0, "C1. 帧事件分发器 1（动画通道A）", maxlen=9000)
dec(0x4C2530, "C2. 帧事件分发器 2（动画通道B）", maxlen=9000)

ida_auto.auto_wait()
idc.qexit(0)
