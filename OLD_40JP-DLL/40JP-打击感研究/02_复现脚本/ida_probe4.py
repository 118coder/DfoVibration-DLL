# -*- coding: utf-8 -*-
"""IDA 探针 4：调试标签 xref → 关键函数（镜头震动/伤害公式）。"""
import ida_auto, ida_funcs, ida_bytes, ida_hexrays, idc, idautils

ida_auto.auto_wait()
OUT = []
def P(*a):
    s = " ".join(str(x) for x in a); OUT.append(s); print(s)

LABELS = {
    "[shake screen]":        0x6FC048,
    "[damage fomula constant]": 0x6C4804,
    "R_GN_DMG":              0x6F70B4,
    "[damage reaction]":     0x6FC2E4,
    "[damage]":              0x6FC388,
    "[critical hit]":        0x6FC2CC,
    "[HIT_RECOVERY]":        0x6F9E10,
    "SCORE_DAMAGE":          0x6CB0C4,
    "Shake1.ani":            0x6C794C,
    "Shake2.ani":            0x6C792C,
}
seen = set()
for nm, va in LABELS.items():
    P("=== %s @%08X ===" % (nm, va))
    for x in idautils.XrefsTo(va):
        f = ida_funcs.get_func(x.frm)
        fstart = f.start_ea if f else 0
        P("   xref@%08X func=%08X" % (x.frm, fstart))
        if fstart and fstart not in seen:
            seen.add(fstart)
    P("")

P("### 反编译被引用的函数")
for fstart in sorted(seen):
    P("  ================= func %08X =================" % fstart)
    P("  entry:", ida_bytes.get_bytes(fstart, 16).hex(' '))
    try:
        P(str(ida_hexrays.decompile(fstart)))
    except Exception as e:
        P("  decompile fail:", e)
    P("")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_probe4.txt","w",encoding="utf-8").write("\n".join(OUT))
idc.qexit(0)
