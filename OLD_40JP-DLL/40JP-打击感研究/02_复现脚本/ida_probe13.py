# -*- coding: utf-8 -*-
"""IDA 探针 13：伤害数字类型映射器(0x679xxx)的调用者 = 伤害数字生成器。"""
import ida_auto, ida_funcs, ida_bytes, ida_hexrays, idc, idautils

ida_auto.auto_wait()
OUT = []
def P(*a):
    s = " ".join(str(x) for x in a); OUT.append(s); print(s)

MAPPERS = [0x6793B4, 0x679FB0, 0x679ABF, 0x679D64]
caller_funcs = set()
for m in MAPPERS:
    n = len(list(idautils.XrefsTo(m)))
    P("### mapper %08X xrefs=%d" % (m, n))
    for x in idautils.XrefsTo(m):
        f = ida_funcs.get_func(x.frm)
        P("   call@%08X func=%s" % (x.frm, ("%08X" % f.start_ea) if f else "?"))
        if f: caller_funcs.add(f.start_ea)
    P("")

P("### 0x6793B4 本体")
try: P(str(ida_hexrays.decompile(0x6793B4)))
except Exception as e: P("fail", e)

P("")
for fa in sorted(caller_funcs):
    f = ida_funcs.get_func(fa)
    P("### caller func %08X size=%s entry=%s allxrefs=%d" % (
        fa, (f.end_ea - f.start_ea) if f else '?',
        (ida_bytes.get_bytes(fa, 16) or b'').hex(' '),
        len(list(idautils.XrefsTo(fa)))))
    try: P(str(ida_hexrays.decompile(fa))[:14000])
    except Exception as e: P("   fail", e)
    P("")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_probe13.txt","w",encoding="utf-8").write("\n".join(OUT))
idc.qexit(0)
