# -*- coding: utf-8 -*-
"""IDA 探针 14：伤害应用链（sub_4D8DF0 的调用者）→ 伤害管线。"""
import ida_auto, ida_funcs, ida_bytes, ida_hexrays, idc, idautils

ida_auto.auto_wait()
OUT = []
def P(*a):
    s = " ".join(str(x) for x in a); OUT.append(s); print(s)

def code_callers(fa):
    """只保留落在很可能是代码段的引用（0x401000..0x6C1000）。"""
    out = []
    for x in idautils.XrefsTo(fa):
        if 0x401000 <= x.frm < 0x6C1000:
            f = ida_funcs.get_func(x.frm)
            out.append((x.frm, f.start_ea if f else 0))
    return out

for label, fa in [("dmg-apply 0x4D8DF0", 0x4D8DF0),
                  ("monster-death 0x4C2A30", 0x4C2A30),
                  ("hp-change 0x4D4D40", 0x4D4D40)]:
    P("### %s 的真实代码调用点" % label)
    cs = code_callers(fa)
    fs = sorted({f for _, f in cs})
    P("   调用点数=%d 函数数=%d: %s" % (len(cs), len(fs), " ".join("%08X" % f for f in fs[:30])))
    for f in fs[:4]:
        ff = ida_funcs.get_func(f)
        P("   ===== caller func %08X size=%s =====" % (f, (ff.end_ea - ff.start_ea) if ff else '?'))
        try: P(str(ida_hexrays.decompile(f))[:8000])
        except Exception as e: P("   fail", e)
    P("")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_probe14.txt","w",encoding="utf-8").write("\n".join(OUT))
idc.qexit(0)
