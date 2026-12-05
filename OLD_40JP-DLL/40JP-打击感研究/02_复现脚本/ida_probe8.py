# -*- coding: utf-8 -*-
"""IDA 探针 8：命中特效路径 + RTDynamicCast 定位（notify38）。"""
import ida_auto, ida_funcs, ida_bytes, ida_hexrays, idc, idautils

ida_auto.auto_wait()
OUT = []
def P(*a):
    s = " ".join(str(x) for x in a); OUT.append(s); print(s)

P("### RT/RTTI 运行时符号")
rtd = 0
for ea, nm in idautils.Names():
    if any(k in nm for k in ("RTDynamicCast", "RTtypeid", "RTIsValid", "CxxThrowException")):
        P("   %08X %s" % (ea, nm))
        if "RTDynamicCast" in nm and not rtd: rtd = ea
P("   RTDynamicCast =", "%08X" % rtd)

P("")
P("### 调用 RTDynamicCast 且附近有 push 0x211 的函数")
if rtd:
    for x in idautils.XrefsTo(rtd):
        f = ida_funcs.get_func(x.frm)
        if not f: continue
        blob = ida_bytes.get_bytes(f.start_ea, f.end_ea - f.start_ea) or b""
        if b'\x68\x11\x02\x00\x00' in blob:
            P("   func=%08X has 0x211, size=%d" % (f.start_ea, f.end_ea - f.start_ea))

P("")
P("### sub_4E88A0 (命中特效路径) 反编译")
try: P(str(ida_hexrays.decompile(0x4E88A0)))
except Exception as e: P("fail", e)

P("")
P("### sub_4E88A0 的调用者")
cs = sorted({x.frm for x in idautils.XrefsTo(0x4E88A0)})
P("   count=%d: %s" % (len(cs), " ".join("%08X" % c for c in cs[:25])))
for c in cs[:4]:
    f = ida_funcs.get_func(c)
    if f:
        P("   ===== caller func %08X (call@%08X) =====" % (f.start_ea, c))
        try: P(str(ida_hexrays.decompile(f.start_ea))[:9000])
        except Exception as e: P("   fail", e)

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_probe8.txt","w",encoding="utf-8").write("\n".join(OUT))
idc.qexit(0)
