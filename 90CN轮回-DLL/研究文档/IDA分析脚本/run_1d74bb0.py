# -*- coding: utf-8 -*-
"""查 sub_1D74BB0 (sub_1C58AC0 调用者) 传参 + vtable 0x3998810 归属"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_1d74bb0.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("##### 1. sub_1D74BB0 反编译 #####")
try:
    f = ida_funcs.get_func(0x1D74BB0)
    if f:
        cf = ida_hexrays.decompile(f)
        w(str(cf) if cf else "  failed")
    else:
        w("  no func")
except Exception as e:
    w(f"  err {e}")

w("")
w("##### 2. sub_1D74BB0 的 sub_1C58AC0 调用上下文 #####")
ea = 0x1D74DE3
lst = []
for _ in range(16):
    ea = idc.prev_head(ea, 0x1D74DE3)
    if ea == idaapi.BADADDR:
        break
    lst.append(ea)
for e in reversed(lst):
    w(f"  0x{e:X}: {idc.GetDisasm(e)}")
w(f"  0x{0x1D74DE3:X}: {idc.GetDisasm(0x1D74DE3)}")

w("")
w("##### 3. vtable 0x3998810 归属 (引用它的 vtable 基址) #####")
# 0x3998810 是一个 vtable 槽地址, 找包含它的 vtable (往前找最近的可执行数据引用)
base = 0x3998810
for off in range(0, 0x100, 4):
    cand = base - off
    if cand <= 0: break
    # 查谁引用 cand (vtable 基址被 mov [reg], offset 引用)
    n = 0
    for x in idautils.XrefsTo(cand, 0):
        fn = ida_funcs.get_func_name(x.frm)
        w(f"  vtable base 0x{cand:X} <- @ 0x{x.frm:X} in {fn}")
        n += 1
        if n > 3: break
    if n > 0:
        break

log.close()
print("DONE")
