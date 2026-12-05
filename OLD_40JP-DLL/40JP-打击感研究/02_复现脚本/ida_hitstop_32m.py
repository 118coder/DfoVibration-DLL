# -*- coding: utf-8 -*-
"""Round 32m: 156B 粒子对象类 → vtable → 物理更新"""
import ida_auto, ida_bytes, ida_funcs, idc
import ida_hexrays
ida_auto.auto_wait()
def P(s): print(s)
def dec(ea, tag, maxlen=8000):
    P("")
    P("### DECOMPILE %08X (%s)" % (ea, tag))
    P("=" * 60)
    try:
        P(str(ida_hexrays.decompile(ea))[:maxlen])
    except Exception as e:
        P("  failed: %r" % e)

dec(0x445B90, "A. sub_445B90 粒子构造（找 vtable 赋值）", maxlen=4000)

# 数据段扫含 0x445D00 或 0x445B90 的指针 → vtable
P("")
P("### B. 数据段扫 0x445B90/0x445D00 引用（vtable 定位）")
for target in (0x445B90, 0x445D00):
    ea = 0x6C1000
    while ea < 0x8F0000:
        if ida_bytes.get_dword(ea) == target:
            P("  %08X 含 %08X（若为表: 表首约 %08X）" % (ea, target, ea - 0))
        ea += 4
ida_auto.auto_wait()
idc.qexit(0)
