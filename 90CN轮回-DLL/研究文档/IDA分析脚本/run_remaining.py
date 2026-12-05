# -*- coding: utf-8 -*-
"""剩余参数地址定位: n2500/评分对象全局/类型字段getter/连击容器/闪避函数"""
import idaapi, idautils, idc, ida_hexrays, ida_name, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_remaining_addr.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def resolve(name):
    ea = idc.get_name_ea_simple(name)
    w(f"  {name} = 0x{ea:X}" if ea != idc.BADADDR else f"  {name} = NOT FOUND")
    return ea

def decompile(fn, addr):
    w(f"===== {fn} (0x{addr:X}) =====")
    try:
        f = ida_funcs.get_func(addr)
        if f is None:
            w("  (no function)")
            return
        cf = ida_hexrays.decompile(f)
        if cf:
            w(str(cf))
        else:
            w("  (decompile failed)")
    except Exception as e:
        w(f"  (error {e})")

w("=== 全局对象地址 ===")
resolve("n2500")
resolve("dword_4187B54")
resolve("dword_4189A98")
resolve("dword_4189AC0")
resolve("dword_4189720")
resolve("dword_4189A98")

w("")
w("=== ui_manager_frame_owner_global 地址 ===")
for n in ["ui_manager_frame_owner_global", "dword_4189AC0"]:
    ea = idc.get_name_ea_simple(n)
    w(f"  {n} = 0x{ea:X}" if ea != idc.BADADDR else f"  {n} = NOT FOUND")

w("")
w("=== 类型字段 getter 函数 (暴击/破招/背击) ===")
for fn, addr in [("sub_1825E60", 0x1825E60), ("sub_1825E30", 0x1825E30),
                 ("sub_1825E50", 0x1825E50), ("sub_1825E40", 0x1825E40)]:
    decompile(fn, addr)

w("")
w("=== 评分核心函数签名 (直接调用用) ===")
for fn, addr in [("sub_1DD3900", 0x1DD3900), ("sub_1DD4040", 0x1DD4040),
                 ("sub_1DD4B90", 0x1DD4B90), ("sub_1DD39E0", 0x1DD39E0),
                 ("sub_1DD40E0", 0x1DD40E0)]:
    decompile(fn, addr)

w("")
w("=== GetExtensionPool 真名解析 (ui_manager_frame_owner_global -> UI对象) ===")
# 在 sub_1E2CE10 里 v3 = GetExtensionPool(ui_manager_frame_owner_global)
# 找调用它的指令, 确认真实函数地址
for ea in range(0x1E2CE10, 0x1E2D200, 1):
    if idc.print_insn_mnem(ea) == "call":
        tgt = idc.get_operand_value(ea, 0)
        fn = idc.get_func_name(tgt)
        if fn and "GetExtensionPool" in fn:
            w(f"  call @ 0x{ea:X} -> {fn} (0x{tgt:X})")
            break

w("")
w("=== n2500 vtable 相关函数调用 (连击 1580 / 闪避 856 / 击杀 3012) ===")
# 从 sub_1DD5050 找 (*n2500+1580) 调用
for ea in range(0x1DD5050, 0x1DD7000, 1):
    d = idc.GetDisasm(ea)
    if '+ 1580' in d or '+1580' in d or '+ 856' in d or '+ 856' in d or '+ 3012' in d:
        w(f"  0x{ea:08X}: {d}")

log.close()
print("DONE")
