# -*- coding: utf-8 -*-
"""40JP 伤害数字咽喉猎杀 第九轮：解剖 0x4B9DB0（世界空间数字咽喉头号候选）。

第八轮：数字渲染器全集 = {0x4B9DB0, 0x4D7960, 0x5FE4F0}。
  0x4D7960 = 图字数字生成器（已解剖，9 个直接调用者全在 UI 街区，无虚表引用）；
  0x5FE4F0 = UI 区多行文本（大概率无关）；
  0x4B9DB0 = 头号候选：数字渲染器 + 池化生成器 + sub_45FE80 类型2 注册（与命中特效同管理器）。
本轮：A. 0x4B9DB0 完整反汇编；B. 其全部调用者+实参；C. 0x5FE4F0 头部速览。
"""
import ida_auto, ida_funcs, idautils, idc

ida_auto.auto_wait()
LO, HI = 0x401000, 0x6C1000

def func_of(ea):
    f = ida_funcs.get_func(ea)
    return f.start_ea if f else None

def dump(ea, label, max_len=300):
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

def callers_with_args(target):
    sites = [x.frm for x in idautils.XrefsTo(target) if LO <= x.frm < HI]
    funcs = set()
    for site in sorted(sites):
        h = site
        pushes = []
        for k in range(16):
            h = idc.prev_head(h)
            if h == idc.BADADDR:
                break
            m = idc.print_insn_mnem(h)
            if m == "push":
                pushes.append((h, idc.generate_disasm_line(h, 0)))
            elif m in ("call", "ret"):
                break
        pushes.reverse()
        fs = func_of(site)
        if fs:
            funcs.add(fs)
        print("\n  site %08X in func %s" % (site, "%08X" % fs if fs else "?"))
        for ph, pl in pushes:
            print("      %08X  %s" % (ph, pl))
    return funcs

dump(0x004B9DB0, "sub_4B9DB0 候选咽喉", 300)

print("\n##### B. 0x4B9DB0 调用者")
funcs = callers_with_args(0x004B9DB0)
print("\n  去重调用者函数:")
for fs in sorted(funcs):
    f = ida_funcs.get_func(fs)
    nc = len([x for x in idautils.XrefsTo(fs) if LO <= x.frm < HI])
    print("    %08X size=%d callers=%d" % (fs, f.end_ea - f.start_ea, nc))

print("\n##### C. 0x5FE4F0 头部")
dump(0x005FE4F0, "sub_5FE4F0", 40)

print("\nDONE")
idc.qexit(0)
