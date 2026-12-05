# -*- coding: utf-8 -*-
"""IDA 探针 7：伤害应用函数调用链 + 命中特效资源串 xref。"""
import ida_auto, ida_funcs, ida_bytes, ida_hexrays, idc, idautils

ida_auto.auto_wait()
OUT = []
def P(*a):
    s = " ".join(str(x) for x in a); OUT.append(s); print(s)

P("### 名字含 Number/NumberSet 的符号")
for ea, nm in idautils.Names():
    if "Number" in nm or "StackNumber" in nm:
        P("   %08X %s" % (ea, nm))
P("")

P("### 命中特效资源串 xrefs")
for nm, va in [("CriticalHit.ani", 0x6F9B48), ("UnionHit.ani", 0x6F9B88),
               ("KnockSmall.ani", 0x6F9AEB), ("HitEffect/Animation/", 0x6F9CFC),
               ("NeopleFontFile", 0x6C29AC), ("MagicHit3.ani", 0x6F9D18),
               ("LightHit.ani", 0x6F9D44)]:
    P("   -- %s @%08X" % (nm, va))
    for x in idautils.XrefsTo(va, 0):
        f = ida_funcs.get_func(x.frm)
        P("      ref@%08X func=%s" % (x.frm, ("%08X" % f.start_ea) if f else "?"))
P("")

P("### sub_4D4D40 (HP 变更) 的调用者")
callers = sorted({x.frm for x in idautils.XrefsTo(0x4D4D40)})
P("   count=%d: %s" % (len(callers), " ".join("%08X" % c for c in callers[:20])))
for c in callers[:6]:
    f = ida_funcs.get_func(c)
    if f:
        P("   ===== caller func %08X (call@%08X) =====" % (f.start_ea, c))
        P("   entry:", ida_bytes.get_bytes(f.start_ea, 12).hex(' '))

P("")
P("### sub_4D49E0 (广播 a2=3 被击) 调用者链")
cl2 = sorted({x.frm for x in idautils.XrefsTo(0x4D49E0)})
P("   count=%d: %s" % (len(cl2), " ".join("%08X" % c for c in cl2[:20])))

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_probe7.txt","w",encoding="utf-8").write("\n".join(OUT))
idc.qexit(0)
