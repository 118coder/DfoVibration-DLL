# -*- coding: utf-8 -*-
"""Round 32k: RTTI 类名 + 发射器方法族"""
import ida_auto, ida_bytes, ida_funcs, idc
import ida_hexrays
ida_auto.auto_wait()
def P(s): print(s)

P("### A. RTTI 类名解析")
for col, tag in [(0x74E4C4, "发射器A"), (0x74E554, "发射器B")]:
    td = ida_bytes.get_dword(col + 12)     # TypeDescriptor
    name = idc.get_strlit_contents(td + 8, -1, 0)
    P("  %s: COL %08X → TD %08X → 类名 %r" % (tag, col, td, name))

P("")
P("### B. 0x490000-0x491000 函数清单")
f = ida_funcs.get_next_func(0x48FFFF)
while f and f.start_ea < 0x491000:
    n = len([x for x in __import__('idautils').XrefsTo(f.start_ea) if 0x401000 <= x.frm < 0x6C1000])
    P("  %08X  size=%-5d callers=%d" % (f.start_ea, f.end_ea - f.start_ea, n))
    f = ida_funcs.get_next_func(f.start_ea)

def dec(ea, tag, maxlen=5000):
    P("")
    P("### DECOMPILE %08X (%s)" % (ea, tag))
    P("=" * 60)
    try:
        P(str(ida_hexrays.decompile(ea))[:maxlen])
    except Exception as e:
        P("  failed: %r" % e)

dec(0x490340, "C1. 0x490340 发射器方法")
dec(0x490370, "C2. 0x490370 发射器方法")
dec(0x490D70, "C3. 0x490D70 发射器方法")
ida_auto.auto_wait()
idc.qexit(0)
