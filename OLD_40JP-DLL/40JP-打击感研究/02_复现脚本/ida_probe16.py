# -*- coding: utf-8 -*-
"""IDA 探针 16：标志位候选函数反编译。"""
import ida_auto, ida_funcs, ida_bytes, ida_hexrays, idc, idautils

ida_auto.auto_wait()
OUT = []
def P(*a):
    s = " ".join(str(x) for x in a); OUT.append(s); print(s)

for fa in (0x423200, 0x423380, 0x44E850, 0x44E8D0, 0x45FE80, 0x43C410, 0x69A5F0):
    f = ida_funcs.get_func(fa)
    n = len(list(idautils.XrefsTo(fa)))
    P("### func %08X xrefs=%d size=%s entry=%s" % (
        fa, n, (f.end_ea - f.start_ea) if f else '?',
        (ida_bytes.get_bytes(fa, 16) or b'').hex(' ')))
    try: P(str(ida_hexrays.decompile(fa))[:5000])
    except Exception as e: P("   fail", e)
    P("")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_probe16.txt","w",encoding="utf-8").write("\n".join(OUT))
idc.qexit(0)
