# -*- coding: utf-8 -*-
"""IDA 探针 3：全 RTTI 列表 + camshake 候选反编译 + broadcast 调用者反编译。"""
import re
import ida_auto, ida_funcs, ida_bytes, ida_hexrays, idc, idautils

ida_auto.auto_wait()
OUT = []
def P(*a):
    s = " ".join(str(x) for x in a); OUT.append(s); print(s)

# A. 全 RTTI
names = []
for s in idautils.Segments():
    nm = idc.get_segm_name(s)
    if nm not in (".data", ".rdata", ".data1"): continue
    a, b = s, idc.get_segm_end(s)
    buf = ida_bytes.get_bytes(a, b - a) or b""
    for m in re.finditer(rb"\.\?A[VU]([A-Za-z0-9_@?$<>:.-]{1,90})@@", buf):
        names.append((m.group(1).decode('latin1'), a + m.start()))
P("### A. RTTI 总数:", len(names))
open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\arad_rtti_classes.txt","w",encoding="utf-8").write(
    "\n".join("%08X\t%s" % (v, n) for n, v in sorted(names, key=lambda x: x[1])))
for kw in ["Number","Num","Digit","Damage","Font","Effect","Shake","Camera",
           "Status","Hit","Attack","Text","Sprite","Wind","Frenzy","Monster","User"]:
    sel = [n for n, v in names if kw.lower() in n.lower()]
    if sel:
        P("  [%s] %d: %s" % (kw, len(sel), ", ".join(sorted(sel)[:25])))

P("")
P("### B. camshake 候选 0x49A320 反编译")
try: P(str(ida_hexrays.decompile(0x49A320)))
except Exception as e: P("fail", e)

P("")
P("### C. broadcast 调用者反编译（找 a2=3 被击 → 伤害管线）")
for fa in (0x496010, 0x4D49E0, 0x4D4D40, 0x4E4430, 0x4E5CE0, 0x57A980):
    P("  ===== func %08X =====" % fa)
    try: P(str(ida_hexrays.decompile(fa)))
    except Exception as e: P("  fail", e)

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_probe3.txt","w",encoding="utf-8").write("\n".join(OUT))
idc.qexit(0)
