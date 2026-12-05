# -*- coding: utf-8 -*-
"""40JP 伤害数字咽喉猎杀 第三轮：解剖 sub_4D5330（头号候选）。

第二轮定案：0x4D71B0（每次命中主处理器）在 DMGAPPLY（虚槽+0x2D8，扣 HP）之后
立刻 cdecl 调 sub_4D5330(attacker, victim, arg_4, damage, clampedDmg, x?, y?, z?)
—— 8 参、esp+0x20。这是 ACT1「结算→顺路生成飘字」的同构位置。
本脚本：完整 dump sub_4D5330 + 其被调者（找数字类型选择/标志位）；顺带
sub_4E5DC0（表现壳）、sub_424AB0(this,500,50)、sub_4D6810（特例路径）。
"""
import ida_auto, ida_funcs, idautils, idc

ida_auto.auto_wait()
LO, HI = 0x401000, 0x6C1000

def in_text(ea): return LO <= ea < HI

def func_of(ea):
    f = ida_funcs.get_func(ea)
    return f.start_ea if f else None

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

def dump(ea, label, max_len=520):
    print("\n===== DISASM %s @ %08X =====" % (label, ea))
    fs = func_of(ea)
    if fs is None:
        print("  (not in a function)"); return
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
    print("\n##### %s func %s" % (label, "%08X" % fs if fs else "?"))
    if fs is None: return
    agg = {}
    for t, site in callees(fs):
        agg.setdefault(t, []).append(site)
    print("  callees=%d:" % len(agg))
    for t in sorted(agg):
        print("    -> %08X  sites(%d): %s" % (t, len(agg[t]), " ".join("%08X" % s for s in agg[t][:10])))

report(0x004D5330, "sub_4D5330(伤害值承接者)")
report(0x004E5DC0, "sub_4E5DC0(表现壳/HITEFF caller)")
report(0x00424AB0, "sub_424AB0(this,500,50)")
report(0x004D6810, "sub_4D6810(特例路径 new 0x80)")

dump(0x004D5330, "sub_4D5330 完整", 520)
dump(0x004E5DC0, "sub_4E5DC0 完整", 160)

print("\nDONE")
idc.qexit(0)
