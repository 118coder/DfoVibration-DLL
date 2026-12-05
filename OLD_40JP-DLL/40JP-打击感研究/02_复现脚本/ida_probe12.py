# -*- coding: utf-8 -*-
"""IDA 探针 12：伤害数字候选反编译 + 屏幕震动创建者。"""
import ida_auto, ida_funcs, ida_bytes, ida_hexrays, idc, idautils

ida_auto.auto_wait()
OUT = []
def P(*a):
    s = " ".join(str(x) for x in a); OUT.append(s); print(s)

for fa, lim in [(0x51BA00, 9000), (0x653120, 7000), (0x679ABF, 2500),
                (0x679D64, 2500), (0x679FB0, 2500), (0x6793B4, 3000),
                (0x44D530, 7000)]:
    f = ida_funcs.get_func(fa)
    xr = len(list(idautils.XrefsTo(fa)))
    P("### func %08X  xrefs=%d  size=%s  entry=%s" % (
        fa, xr, (f.end_ea - f.start_ea) if f else '?',
        (ida_bytes.get_bytes(fa, 12) or b'').hex(' ')))
    try: P(str(ida_hexrays.decompile(fa))[:lim])
    except Exception as e: P("   fail", e)
    P("")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_probe12.txt","w",encoding="utf-8").write("\n".join(OUT))
idc.qexit(0)
