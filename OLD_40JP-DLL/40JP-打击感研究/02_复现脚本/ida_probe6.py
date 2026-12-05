# -*- coding: utf-8 -*-
"""IDA 探针 6：RTTI 描述符反解 vftable + IRDMonster cast 点（notify38）+ R_GN_DMG。"""
import ida_auto, ida_funcs, ida_bytes, ida_hexrays, idc, idautils

ida_auto.auto_wait()
OUT = []
def P(*a):
    s = " ".join(str(x) for x in a); OUT.append(s); print(s)

def deref(va):
    return ida_bytes.get_dword(va)

def resolve_vftable(td_va, label):
    """RTTI Type Descriptor -> COL -> vftable."""
    P("### %s type_desc=%08X" % (label, td_va))
    cols = [x.frm for x in idautils.XrefsTo(td_va, 0)]
    P("   COL refs:", " ".join("%08X" % c for c in cols[:6]))
    for col in cols[:4]:
        # COL layout: +0 signature, +4 offset, +8 cd, +12 TD ptr, +16 CHD ptr
        if deref(col + 12) != td_va:
            continue
        vts = [x.frm for x in idautils.XrefsTo(col, 0)]
        for vt4 in vts[:4]:
            P("   vftable @%08X" % (vt4 + 4))
            return vt4 + 4
    return 0

vts_num = resolve_vftable(0x790044, "CNRDStackNumberSet")
vts_nset = resolve_vftable(0x77F708, "CNNumberSet@nengine")
P("")

for label, vt in (("CNRDStackNumberSet", vts_num), ("CNNumberSet", vts_nset)):
    if not vt: continue
    P("### 引用 %s vftable(%08X) 的函数" % (label, vt))
    for x in idautils.XrefsTo(vt, 0):
        f = ida_funcs.get_func(x.frm)
        P("   ref@%08X func=%s" % (x.frm, ("%08X" % f.start_ea) if f else "?"))
    P("")

P("### IRDMonster type descriptor 0x77F8D0 的引用（cast 点 = notify38 候选）")
for x in idautils.XrefsTo(0x77F8D0, 0):
    f = ida_funcs.get_func(x.frm)
    P("   ref@%08X func=%s" % (x.frm, ("%08X" % f.start_ea) if f else "?"))

P("")
P("### func 0x4C3810 (R_GN_DMG) 反编译")
try: P(str(ida_hexrays.decompile(0x4C3810)))
except Exception as e: P("fail", e)

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_probe6.txt","w",encoding="utf-8").write("\n".join(OUT))
idc.qexit(0)
