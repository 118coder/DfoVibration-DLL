# -*- coding: utf-8 -*-
"""IDA 探针 10：伤害应用函数 + notify38(0x211+RTDynamicCast) 小函数。"""
import ida_auto, ida_funcs, ida_bytes, ida_hexrays, idc, idautils

ida_auto.auto_wait()
OUT = []
def P(*a):
    s = " ".join(str(x) for x in a); OUT.append(s); print(s)

TARGETS = [
    ("dmg-apply-caller 0x4D8DF0", 0x4D8DF0),
    ("notify? 0x4C2A30", 0x4C2A30),
    ("notify? 0x4E5B50", 0x4E5B50),
    ("notify? 0x4E4710", 0x4E4710),
    ("notify? 0x4E5030", 0x4E5030),
    ("notify? 0x475810", 0x475810),
]
for label, fa in TARGETS:
    P("### %s" % label)
    P("   entry:", (ida_bytes.get_bytes(fa, 16) or b'').hex(' '))
    try: P(str(ida_hexrays.decompile(fa)))
    except Exception as e: P("   fail", e)
    P("")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_probe10.txt","w",encoding="utf-8").write("\n".join(OUT))
idc.qexit(0)
