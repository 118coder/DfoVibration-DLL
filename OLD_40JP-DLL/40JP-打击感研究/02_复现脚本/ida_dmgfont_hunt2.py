# -*- coding: utf-8 -*-
"""40JP 伤害数字咽喉猎杀 第二轮：ret 归因出的三个编排者定点深挖。

首测探针 ret 归因（40jp_probe_run1.log）：
  DMGAPPLY  102 次全部 ret=004D73F8  → 伤害结算编排者（持有伤害值）
  HITEFF    112 次全部 ret=004E5E76  → 命中表现编排者（DIE2 0x4E5B50 同街区）
  ATTACKED  105 次全部 ret=004D7932  → 被击处理编排者

ACT1 架构：结算函数（有值+有坐标）顺路调飘字咽喉 → 重点读 0x4D73F8 所在函数，
找「带伤害值参数的被调者」。同时追 NeopleFontFile / CriticalHit.ani 字符串引用者。
"""
import ida_auto, ida_funcs, idautils, ida_bytes, idc

ida_auto.auto_wait()

LO, HI = 0x401000, 0x6C1000

def in_text(ea):
    return LO <= ea < HI

def func_of(ea):
    f = ida_funcs.get_func(ea)
    return f.start_ea if f else None

def callers(ea):
    fs = func_of(ea)
    if fs is None: return []
    return sorted({x.frm for x in idautils.XrefsTo(fs) if in_text(x.frm)})

def callees(ea):
    fs = func_of(ea)
    if fs is None: return []
    f = ida_funcs.get_func(fs)
    out = []
    for h in idautils.Heads(f.start_ea, f.end_ea):
        if idc.print_insn_mnem(h) == "call":
            t = idc.get_operand_value(h, 0)
            if in_text(t):
                out.append((t, h))
    return out

def dump_disasm(ea, label, max_len=400):
    print("\n===== DISASM %s @ %08X =====" % (label, ea))
    fs = func_of(ea)
    if fs is None:
        print("  (not in a function)")
        return
    f = ida_funcs.get_func(fs)
    print("  bounds %08X..%08X size=%d" % (f.start_ea, f.end_ea, f.end_ea - f.start_ea))
    n = 0
    for h in idautils.Heads(f.start_ea, f.end_ea):
        print("  %08X  %s" % (h, idc.generate_disasm_line(h, 0)))
        n += 1
        if n >= max_len:
            print("  ... (truncated)")
            break

def report(ea, label):
    fs = func_of(ea)
    print("\n##### %s: 站点 %08X 所在函数 %s" % (label, ea, "%08X" % fs if fs else "?"))
    if fs is None: return
    cl = callees(fs)
    f = ida_funcs.get_func(fs)
    print("  bounds %08X..%08X size=%d callers=%d callees=%d"
          % (f.start_ea, f.end_ea, f.end_ea - f.start_ea, len(callers(fs)), len(cl)))
    agg = {}
    for t, site in cl:
        agg.setdefault(t, []).append(site)
    for t in sorted(agg):
        print("    -> %08X  sites(%d): %s" % (t, len(agg[t]), " ".join("%08X" % s for s in agg[t][:8])))

# ---- 三个编排者 ----
report(0x004D73F8, "结算编排者(DMGAPPLY caller)")
report(0x004E5E76, "表现编排者(HITEFF caller)")
report(0x004D7932, "被击编排者(ATTACKED caller)")

# ---- 字符串引用 ----
print("\n##### 字符串引用")
def find_str(sub):
    out = []
    for s in idautils.Strings():
        try:
            sv = str(s)
        except Exception:
            continue
        if sub in sv:
            out.append((s.ea, sv))
    return out

for sub in ("NeopleFontFile", "CriticalHit", "UnionHit", "imgfont", "ImgFont", "FontFile"):
    for ea, sv in find_str(sub):
        xr = [x.frm for x in idautils.XrefsTo(ea) if in_text(x.frm)]
        print("  str %r @ %08X xrefs=%s" % (sv[:48], ea, " ".join("%08X" % x for x in xr[:12])))
        for x in xr[:6]:
            fs = func_of(x)
            if fs:
                print("      in func %08X" % fs)

# ---- 关键编排者完整反汇编（人工读流程用）----
dump_disasm(func_of(0x004D73F8) or 0x004D73F8, "结算编排者", 400)
dump_disasm(func_of(0x004E5E76) or 0x004E5E76, "表现编排者", 400)

print("\nDONE")
idc.qexit(0)
