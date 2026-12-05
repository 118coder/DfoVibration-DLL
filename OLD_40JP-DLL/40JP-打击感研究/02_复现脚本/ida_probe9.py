# -*- coding: utf-8 -*-
"""IDA 探针 9：数字/伤害数字类 vftable 方法 + 调用者。"""
import ida_auto, ida_funcs, ida_bytes, ida_hexrays, idc, idautils

ida_auto.auto_wait()
OUT = []
def P(*a):
    s = " ".join(str(x) for x in a); OUT.append(s); print(s)

P("### 全部 RTTI 类名里含 RD 且含 Hit/Damage/Num/Font/Effect/Text/Object 的")
names = []
for ea, nm in idautils.Names():
    if nm.startswith("??_R0?AV"):
        names.append((ea, nm))
for ea, nm in names:
    low = nm.lower()
    if "rd" in low and any(k in low for k in ("hit","damage","num","font","effect","text")):
        P("   %08X %s" % (ea, nm))

for label, vt in (("CNNumberSet", 0x6C38FC), ("CNRDStackNumberSet", 0x6C6500)):
    P("")
    P("### %s vftable @%08X 方法表" % (label, vt))
    for k in range(0, 40):
        fn = ida_bytes.get_dword(vt + 4 * k)
        if not fn:
            break
        f = ida_funcs.get_func(fn)
        xr = len(list(idautils.XrefsTo(fn)))
        P("   [%2d] %08X  xrefs=%d" % (k, fn, xr))

P("")
P("### CNRDStackNumberSet vftable 方法 0..20 的调用者函数")
seen = set()
for k in range(0, 21):
    fn = ida_bytes.get_dword(0x6C6500 + 4 * k)
    if not fn: break
    for x in idautils.XrefsTo(fn):
        f = ida_funcs.get_func(x.frm)
        if f and f.start_ea not in seen:
            seen.add(f.start_ea)
            P("   [%2d] call@%08X -> func %08X" % (k, x.frm, f.start_ea))

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_probe9.txt","w",encoding="utf-8").write("\n".join(OUT))
idc.qexit(0)
