# -*- coding: utf-8 -*-
"""Round 24: 命中判定几何本体
A. sub_4E62B0 —— 盒重叠测试核心（攻方盒 vs 目标盒）
B. vt+200（目标受击盒 getter）槽位 + 反编译
C. 盒对象来源: sub_4B2970（攻击上下文盒设置）/ sub_4A3450（this+388 清理）
D. sub_4E82B0（本地扫掠）的调用者 —— 候选目标枚举在哪
E. sub_4AED00 / sub_4AED20 —— 扫掠前置门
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

dec(0x4E62B0, "A. 盒重叠测试核心（vt+480 内部调用）", maxlen=8000)

t200 = ida_bytes.get_dword(VT + 200)
P("")
P("### B. vt+200 = %08X" % t200)
if 0x401000 <= t200 < 0x6C1000:
    dec(t200, "vt+200 目标受击盒 getter", maxlen=5000)

dec(0x4B2970, "C1. 攻击上下文盒设置（4E7440 a2≠0）", maxlen=8000)
dec(0x4A3450, "C2. this+388 清理（4E7440 a2==0）", maxlen=4000)

P("")
P("### D. sub_4E82B0 调用者（候选枚举）")
for x in idautils.XrefsTo(0x4E82B0):
    f2 = ida_funcs.get_func(x.frm)
    if f2 and 0x401000 <= f2.start_ea < 0x6C1000:
        P("  %08X in %08X" % (x.frm, f2.start_ea))

dec(0x4AED00, "E1. 扫掠前置门1（a1+97 区）", maxlen=5000)
dec(0x4AED20, "E2. 扫掠前置门2", maxlen=5000)

ida_auto.auto_wait()
idc.qexit(0)
