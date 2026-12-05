# -*- coding: utf-8 -*-
"""Round 33c: D3D 封装层（0x67A000-0x690000）
A. 函数清单（找薄包装）
B. Direct3DCreate8 调用者函数反编译 → 设备全局
"""
import ida_auto, ida_funcs, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

def dec(ea, tag, maxlen=5000):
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

P("### A. 0x67A000-0x690000 函数清单（size ≤ 200 的薄包装）")
f = ida_funcs.get_next_func(0x679FFF)
n = 0
while f and f.start_ea < 0x690000:
    sz = f.end_ea - f.start_ea
    if sz <= 200:
        c = len([x for x in idautils.XrefsTo(f.start_ea) if 0x401000 <= x.frm < 0x6C1000])
        P("  %08X  size=%-4d callers=%d" % (f.start_ea, sz, c))
        n += 1
    f = ida_funcs.get_next_func(f.start_ea)
P("  薄包装共 %d" % n)

dec(0x67BA36, "B. Direct3DCreate8 调用者")

ida_auto.auto_wait()
idc.qexit(0)
