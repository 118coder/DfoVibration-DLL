# -*- coding: utf-8 -*-
"""IDA 探针 2：RTTI 全文件、资源字符串、broadcast 调用者、camshake 候选调用数。"""
import re
import ida_auto, ida_funcs, ida_bytes, ida_hexrays, idc, idautils, ida_segment

ida_auto.auto_wait()
OUT = []
def P(*a):
    s = " ".join(str(x) for x in a); OUT.append(s); print(s)

segs = [(idc.get_segm_name(s), s, idc.get_segm_end(s)) for s in idautils.Segments()]
def sec_of(ea):
    for nm, a, b in segs:
        if a <= ea < b: return nm
    return "?"

P("### A. RTTI 全文件搜索 '.?AV' / '.?AU'")
found = 0
for nm, a, b in segs:
    buf = ida_bytes.get_bytes(a, b - a) or b""
    for m in re.finditer(rb"\.\?A[VU]([A-Za-z0-9_@?$<>:.-]{1,90})@@", buf):
        va = a + m.start()
        name = m.group(1).decode('latin1')
        if found < 60:
            P("   %-8s %08X  %s" % (nm, va, name))
        found += 1
P("   total:", found)
# 也看看关键类名（可能无 .?AV 前缀）
P("")
P("### B. 含关键字的名字（任意形式）")
for kw in ["IRDMonster", "NumberObject", "RDNumber", "CNFrenzy", "CNWindShaker",
           "Camera", "CNUser", "ActiveStatus", "DamageFont", "DAMAGE", "NUMBER"]:
    hits = []
    for nm, a, b in segs:
        if nm not in (".rdata", ".data", ".data1"): continue
        buf = ida_bytes.get_bytes(a, b - a) or b""
        for m in re.finditer(re.escape(kw.encode()), buf):
            hits.append(a + m.start())
    P("   %-16s n=%d  %s" % (kw, len(hits), " ".join("%08X" % h for h in hits[:10])))

P("")
P("### C. broadcast sub_426820 的调用者（找 a2=3 被击调用点 → 伤害管线）")
for x in idautils.XrefsTo(0x426820):
    f = ida_funcs.get_func(x.frm)
    P("   call@%08X func=%s" % (x.frm, ("%08X" % f.start_ea) if f else "?"))

P("")
P("### D. camshake 候选的调用者数量")
CAMS = [0x00422670,0x0042F160,0x004372E0,0x0048F700,0x00492030,0x0049A320,
        0x004ECFE0,0x004F50F0,0x00528140,0x00528390,0x00591450,0x00592920]
for c in CAMS:
    n = len(list(idautils.XrefsTo(c)))
    P("   %08X callers=%d" % (c, n))

P("")
P("### E. 玩家对象全局候选 dword_8F7C04 / dword_8F7C08")
for va in (0x8F7C04, 0x8F7C08, 0x8F7C00):
    n = len(list(idautils.XrefsTo(va)))
    P("   %08X xrefs=%d" % (va, n))

P("")
P("### F. sender 0x432EA0 反编译（看参数布局）")
try:
    P(str(ida_hexrays.decompile(0x432EA0)))
except Exception as e:
    P("  fail", e)

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_probe2.txt", "w", encoding="utf-8").write("\n".join(OUT))
idc.qexit(0)
