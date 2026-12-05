# -*- coding: utf-8 -*-
"""IDA 探针 19：sub_4B3DF0 工厂 + 调用者分布。"""
import ida_auto, ida_funcs, ida_bytes, ida_hexrays, idc, idautils

ida_auto.auto_wait()
OUT = []
def P(*a):
    s = " ".join(str(x) for x in a); OUT.append(s); print(s)

P("### sub_4B3DF0 本体")
try: P(str(ida_hexrays.decompile(0x4B3DF0)))
except Exception as e: P("fail", e)

cs = [x.frm for x in idautils.XrefsTo(0x4B3DF0) if 0x401000 <= x.frm < 0x6C1000]
fs = sorted({ida_funcs.get_func(c).start_ea for c in cs if ida_funcs.get_func(c)})
P("")
P("### sub_4B3DF0 代码调用点=%d 函数=%d" % (len(cs), len(fs)))
P("   " + " ".join("%08X" % f for f in fs[:60]))

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_probe19.txt","w",encoding="utf-8").write("\n".join(OUT))
idc.qexit(0)
