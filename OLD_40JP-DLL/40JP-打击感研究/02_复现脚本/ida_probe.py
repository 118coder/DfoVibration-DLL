# -*- coding: utf-8 -*-
"""IDA 探针：RTTI 类名全表 + 状态串 xrefs + 关键函数反编译。"""
import re
import ida_auto, ida_funcs, ida_bytes, ida_nalt, ida_hexrays, idc, idautils, ida_segment, ida_name

ida_auto.auto_wait()
OUT = []

def P(*a):
    s = " ".join(str(x) for x in a)
    OUT.append(s)
    print(s)

P("### 1. MSVC RTTI 类名全表 ('.?AV<name>@@')")
rtti = {}
seg = ida_segment.get_segm_by_name(".rdata")
data_all = ida_bytes.get_bytes(seg.start_ea, seg.end_ea - seg.start_ea) or b""
for m in re.finditer(rb"\.\?AV([A-Za-z0-9_@?$<>:-]{1,80})@@", data_all):
    name = m.group(1).decode('latin1')
    va = seg.start_ea + m.start()
    rtti.setdefault(name, va)
P("  total classes:", len(rtti))
KEY = ["Number", "Damage", "Font", "Camera", "Shaker", "Monster", "Character",
       "User", "Frenzy", "Status", "Wind", "Effect", "Hit", "Attack", "Skill"]
for k in KEY:
    sel = [(n, v) for n, v in rtti.items() if k.lower() in n.lower()]
    if sel:
        P("  -- [%s] --" % k)
        for n, v in sorted(sel)[:40]:
            P("     %-40s @%08X" % (n, v))

P("")
P("### 2. 状态串 xrefs")
for nm, va in [("HK_STYLE", 0x6C3974), ("HK_TECHNIC", 0x6C3980),
               ("VICTORY_UP_LOOP", 0x724A30), ("R_STAGE_FINALE", 0x6F9A94),
               ("IRDMonster_str", 0x6F98E9)]:
    P("  -- %s @%08X" % (nm, va))
    for x in idautils.XrefsTo(va):
        f = ida_funcs.get_func(x.frm)
        P("     from %08X  func=%s" % (x.frm, ("%08X" % f.start_ea) if f else "?"))

P("")
P("### 3. 函数包含 0x426ABD (push HK_TECHNIC 处) + 反编译")
f = ida_funcs.get_func(0x426ABD)
if f:
    P("  func %08X - %08X" % (f.start_ea, f.end_ea))
    P("  entry bytes:", ida_bytes.get_bytes(f.start_ea, 16).hex(' '))
    try:
        cf = ida_hexrays.decompile(f.start_ea)
        P(str(cf))
    except Exception as e:
        P("  decompile failed:", e)

P("")
P("### 4. 函数 0x432EA0 (sender) 概览")
f = ida_funcs.get_func(0x432EA0)
P("  func:", ("%08X-%08X" % (f.start_ea, f.end_ea)) if f else "?")
P("  entry bytes:", ida_bytes.get_bytes(0x432EA0, 16).hex(' '))
n_callers = 0
for x in idautils.XrefsTo(0x432EA0):
    n_callers += 1
P("  xref count:", n_callers)

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_probe1.txt", "w", encoding="utf-8").write("\n".join(OUT))
idc.qexit(0)
