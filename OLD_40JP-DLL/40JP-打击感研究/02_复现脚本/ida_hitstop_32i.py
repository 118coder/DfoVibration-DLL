# -*- coding: utf-8 -*-
"""Round 32i: 发射器双虚表对比（0x6C3908 vs 0x6C3AA8）——粒子系统类族全貌"""
import ida_auto, ida_bytes, ida_funcs, idc
import ida_hexrays
ida_auto.auto_wait()
def P(s): print(s)

for base, tag in [(0x6C3908, "发射器虚表A"), (0x6C3AA8, "发射器虚表B")]:
    P("")
    P("### %s @ %08X 槽位清单" % (tag, base))
    for i in range(16):
        v = ida_bytes.get_dword(base + i * 4)
        if 0x401000 <= v < 0x6C1000:
            f = ida_funcs.get_func(v)
            sz = f.end_ea - f.start_ea if f else 0
            P("  +%-3d → %08X (size %d)" % (i * 4, v, sz))
        else:
            P("  +%-3d → %08X (非代码)" % (i * 4, v))
            break

# 汇总两个虚表全部槽
P("")
P("### 全槽展开（到第一个非代码为止，最多 40 槽）")
for base, tag in [(0x6C3908, "A"), (0x6C3AA8, "B")]:
    P("--- %s ---" % tag)
    for i in range(40):
        v = ida_bytes.get_dword(base + i * 4)
        if not (0x401000 <= v < 0x6C1000):
            P("  +%-3d → %08X (界外,停)" % (i * 4, v))
            break
        P("  +%-3d → %08X" % (i * 4, v))
ida_auto.auto_wait()
idc.qexit(0)
