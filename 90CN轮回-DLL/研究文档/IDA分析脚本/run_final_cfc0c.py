# -*- coding: utf-8 -*-
"""第三轮: 评分事件产生源 + 最终击杀 +0xC0C 写入者 + p_i 事件管理器"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_final_cfc0c.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def decompile(fn, addr):
    w(f"===== {fn} (0x{addr:X}) =====")
    try:
        f = ida_funcs.get_func(addr)
        if f is None:
            w("  (no function)")
            return
        cf = ida_hexrays.decompile(f)
        w(str(cf) if cf else "  (decompile failed)")
    except Exception as e:
        w(f"  (error {e})")

def xrefs(addr, name):
    w(f"--- xrefs of {name} (0x{addr:X}) ---")
    for xr in idautils.XrefsTo(addr):
        w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

# ============ A. 事件分发中心 ============
w("########## A. 事件分发中心 ##########")
w("")
decompile("sub_1E2D840 (sub_1DD9180 五连调用者=判定分发)", 0x1E2D840)
w("")
decompile("sub_1DD82E0 (事件8 处理器)", 0x1DD82E0)
w("")
decompile("sub_136E860 (sub_136CFC0 满足后的奖励)", 0x136E860)
w("")
decompile("sub_136EBC0 (case50-56 奖励)", 0x136EBC0)
w("")
decompile("sub_137EB80 (case50-56 判定)", 0x137EB80)
w("")
decompile("sub_1372F40 (case49 判定)", 0x1372F40)
w("")
decompile("sub_1CB60F0 (事件14 取值)", 0x1CB60F0)
w("")
decompile("sub_8F15A0 (+0xC0C 写入者1)", 0x8F15A0)
w("")
decompile("sub_11C93C0 (+0xC0C 写入者2)", 0x11C93C0)
w("")
decompile("sub_11CAB90 (+0xC0C 写入者3)", 0x11CAB90)
w("")
decompile("sub_1826B30 (UI +0xEF4 写入者)", 0x1826B30)

# ============ B. 事件类型产生源 ============
w("")
w("########## B. 事件类型产生源 ##########")
w("")
for addr, name in [(0x1DD93B0, "sub_1DD93B0"), (0x1DD9590, "sub_1DD9590"),
                   (0x1DD97D0, "sub_1DD97D0"), (0x1DD9960, "sub_1DD9960"),
                   (0x1DD9AF0, "sub_1DD9AF0 (击杀计数容器)"),
                   (0x1DD6300, "sub_1DD6300"), (0x1DD9B70, "sub_1DD9B70"),
                   (0x1DD9E20, "sub_1DD9E20")]:
    xrefs(addr, name)
    w("")

w("")
w("--- 发送事件 19 (0x13) 的位置: n2500+3012 调用前 push 13h ---")
for xr in idautils.XrefsTo(0x3012 if False else 0):
    pass
# 在引用 n2500 的函数里找 push 13h 紧跟 3012 vtable 调用
seen = set()
for xr in idautils.XrefsTo(0x4294CE8):
    fn = idc.get_func_name(xr.frm)
    if fn in seen:
        continue
    seen.add(fn)
    f = ida_funcs.get_func(xr.frm)
    if f is None:
        continue
    for ea in range(f.start_ea, f.end_ea):
        if idc.print_insn_mnem(ea) == "push":
            op = idc.get_operand_value(ea, 0)
            if op == 0x13:
                # 看附近是否有 vtable 调用 (+0BC4h = 3012)
                for ea2 in range(ea, min(ea + 40, f.end_ea)):
                    d = idc.GetDisasm(ea2)
                    if "0BC4h" in d and "call" in d.lower():
                        w(f"  push 13h @0x{ea:08X} ({fn}) -> call [..+0BC4h] @0x{ea2:08X}")
                        break

w("")
w("--- p_i 全局符号解析 ---")
for n in ["p_i", "p_i_0", "dword_4294EF4"]:
    ea = idc.get_name_ea_simple(n)
    w(f"  {n} = 0x{ea:X}" if ea != idc.BADADDR else f"  {n} = NOT FOUND")

w("")
w("--- sub_1E2D840 的调用者 (判定分发中心调用者) ---")
xrefs(0x1E2D840, "sub_1E2D840")

log.close()
print("DONE")
