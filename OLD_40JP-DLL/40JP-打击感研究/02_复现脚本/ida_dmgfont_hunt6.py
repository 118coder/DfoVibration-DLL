# -*- python: utf-8 -*-
"""40JP 伤害数字咽喉猎杀 第六轮：精灵装载器字符串全谱 + 主处理器尾部 + 生成器家族。

第五轮排除 0x4DB480（状态->动画映射）。本轮三件事：
  A. sub_431860(装载 .ani/精灵) 全部调用者 + 压入的字符串 → 数字图字资源名必在列；
  B. 0x4D71B0 尾部（0x4D76A6..0x4D795D，第二轮 dump 被 400 行截断，ATTACKED 调用点在内）；
  C. 0x4D7960..0x4D8600 池化生成器家族逐个看头 40 条指令（找带数值参数/字体者）。
"""
import ida_auto, ida_funcs, idautils, idc, ida_bytes

ida_auto.auto_wait()
LO, HI = 0x401000, 0x6C1000

def func_of(ea):
    f = ida_funcs.get_func(ea)
    return f.start_ea if f else None

def dump_range(lo, hi, label):
    print("\n===== DISASM %s [%08X..%08X) =====" % (label, lo, hi))
    h = lo
    while h < hi:
        print("  %08X  %s" % (h, idc.generate_disasm_line(h, 0)))
        h = idc.next_head(h, hi)
        if h == idc.BADADDR:
            break

def head(ea, label, n=40):
    print("\n===== HEAD %s @ %08X =====" % (label, ea))
    fs = func_of(ea)
    if fs is None:
        print("  (not in a function)"); return
    f = ida_funcs.get_func(fs)
    print("  bounds %08X..%08X size=%d" % (f.start_ea, f.end_ea, f.end_ea - f.start_ea))
    h, k = f.start_ea, 0
    while h < f.end_ea and k < n:
        print("  %08X  %s" % (h, idc.generate_disasm_line(h, 0)))
        h = idc.next_head(h, f.end_ea)
        k += 1

def get_str(ea):
    s = idc.get_strlit_contents(ea, -1, 0)
    if s:
        try:
            return s.decode("latin1")
        except Exception:
            return repr(s)
    return None

# ---- A. sub_431860 调用者 + 字符串 ----
print("##### A. sub_431860(精灵装载) 调用者字符串谱")
for x in idautils.XrefsTo(0x00431860):
    if not (LO <= x.frm < HI):
        continue
    # 向上找 push offset str
    h = x.frm
    s = None
    for k in range(8):
        h = idc.prev_head(h)
        if h == idc.BADADDR:
            break
        if idc.print_insn_mnem(h) == "push":
            v = idc.get_operand_value(h, 0)
            if idc.get_operand_type(h, 0) == 5 or v > HI:
                s = get_str(v)
                if s:
                    break
        elif idc.print_insn_mnem(h) in ("call", "ret"):
            break
    fs = func_of(x.frm)
    print("  site %08X func %s  str=%r" % (x.frm, "%08X" % fs if fs else "?", s))

# ---- B. 主处理器尾部 ----
dump_range(0x004D76A6, 0x004D7960, "0x4D71B0 尾部")

# ---- C. 生成器家族 ----
for ea in (0x004D7960, 0x004D7C60, 0x004D7F30, 0x004D8170, 0x004D82D0,
           0x004D83E0, 0x004D84F0, 0x004D8600):
    head(ea, "家族", 42)

print("\nDONE")
idc.qexit(0)
