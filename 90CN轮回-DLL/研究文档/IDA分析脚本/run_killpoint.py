# -*- coding: utf-8 -*-
import idaapi, idautils, idc, ida_hexrays, ida_funcs, ida_bytes

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_killpoint_combo.txt"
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
        if cf:
            w(str(cf))
        else:
            w("  (decompile failed)")
    except Exception as e:
        w(f"  (error {e})")

w("=== 击杀点存储 sub_1DD3AA0 ===")
decompile("sub_1DD3AA0", 0x1DD3AA0)

w("")
w("=== n2500 vtable 解析 (连击 1580 / 闪避 856 / 槽 3028 / 击杀 3012) ===")
# n2500 = 0x4294CE8, *n2500 = vtable
vt = idc.get_operand_value(0, 0)
# 直接读 0x4294CE8 处的 vtable 引用不方便, 用 n2500 符号
n2500_ea = idc.get_name_ea_simple("n2500")
w(f"n2500 = 0x{n2500_ea:X}")
# 找 n2500 的 vtable 是谁: 从 sub_1DD4D60 里 (*n2500 + 3028)(n2500)
# 需要 vtable 地址, 从二进制读: 0x4294CE8 是一个 dword 指向对象, 对象首 dword 是 vtable
w("")
w("=== 从反编译里确认 (*n2500 + OFF) 调用的偏移值 ===")
w("(sub_1DD4D60 用 +3028 取槽号; sub_1593960 用 +856 判断闪避; sub_1DD5050 用 +1580 取连击容器; sub_1DD9B70 用 +3012 发击杀点)")
# 列出 n2500 被引用时用到的所有 vtable 偏移
offsets = set()
for xr in idautils.XrefsTo(n2500_ea):
    fn = idc.get_func_name(xr.frm)
    # 在函数内找 "(*n2500 + N)" 或 "[eax+N]" 形式的调用
    pass

w("")
w("=== sub_1DD3A70 / sub_1DD3AA0 系列 (评分点写入) 交叉引用 ===")
for addr in [0x1DD3AA0, 0x1DD3A70, 0x1DD3B00, 0x1DD3B50]:
    for xr in idautils.XrefsTo(addr):
        w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} -> call sub_{addr:X}")

log.close()
print("DONE")
