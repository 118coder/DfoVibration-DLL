# -*- coding: utf-8 -*-
"""40JP 伤害数字咽喉猎杀 第七轮（决胜）：解剖 sub_4D7960 = 数字生成器。

第六轮铁证：sub_4D7960 开头 sprintf("%d", abs(arg_C)) + strlen + dword_99FCC8 全局
管理器 + arg_10 类型分派（cmp 2 → 0x2C/0x40）→ 这就是飘字数字生成器。
本轮：
  A. sub_4D7960 完整反汇编（760B 全量）；
  B. 全部调用者 + 每个调用点压入的实参（最后 8 个 push）→ 类型谱（40JP 版 a5）；
  C. 调用者函数清单（去重）→ 看是否覆盖 结算/DOT/回复 等全部伤害来源（= 咽喉特征）。
"""
import ida_auto, ida_funcs, idautils, idc

ida_auto.auto_wait()
LO, HI = 0x401000, 0x6C1000
TARGET = 0x004D7960

def func_of(ea):
    f = ida_funcs.get_func(ea)
    return f.start_ea if f else None

def dump(ea, label, max_len=400):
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

# ---- A. 全量 ----
dump(TARGET, "sub_4D7960 数字生成器", 400)

# ---- B/C. 调用者 + 实参谱 ----
print("\n##### B. sub_4D7960 调用者实参谱")
caller_funcs = set()
sites = []
for x in idautils.XrefsTo(TARGET):
    if not (LO <= x.frm < HI):
        continue
    sites.append(x.frm)
    fs = func_of(x.frm)
    if fs:
        caller_funcs.add(fs)

for site in sorted(sites):
    h = site
    pushes = []
    for k in range(14):
        h = idc.prev_head(h)
        if h == idc.BADADDR:
            break
        m = idc.print_insn_mnem(h)
        if m == "push":
            line = idc.generate_disasm_line(h, 0)
            pushes.append((h, line))
        elif m in ("call", "ret"):
            break
    pushes.reverse()
    fs = func_of(site)
    print("\n  site %08X in func %s" % (site, "%08X" % fs if fs else "?"))
    for ph, pl in pushes:
        print("      %08X  %s" % (ph, pl))

print("\n##### C. 调用者函数去重（共 %d 站点 / %d 函数）" % (len(sites), len(caller_funcs)))
for fs in sorted(caller_funcs):
    f = ida_funcs.get_func(fs)
    print("  %08X  size=%d" % (fs, f.end_ea - f.start_ea))

print("\nDONE")
idc.qexit(0)
