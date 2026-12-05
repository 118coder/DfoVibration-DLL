# -*- coding: utf-8 -*-
"""Round 32n: 粒子 vtable off_6C606C 全槽 + RTTI + 物理更新方法"""
import ida_auto, ida_bytes, ida_funcs, idc
import ida_hexrays
ida_auto.auto_wait()
def P(s): print(s)

base = 0x6C606C
P("### A. 粒子 vtable @ %08X 槽位" % base)
for i in range(24):
    v = ida_bytes.get_dword(base + i * 4)
    P("  +%-3d → %08X %s" % (i * 4, v, "" if 0x401000 <= v < 0x6C1000 else "(非代码)"))

# RTTI
col = ida_bytes.get_dword(base - 4)
if 0x6C1000 <= col < 0x8F0000:
    td = ida_bytes.get_dword(col + 12)
    P("")
    P("### B. RTTI 类名: %r" % idc.get_strlit_contents(td + 8, -1, 0))

ida_auto.auto_wait()
idc.qexit(0)
