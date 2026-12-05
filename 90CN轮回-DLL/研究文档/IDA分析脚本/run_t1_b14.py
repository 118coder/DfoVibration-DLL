# -*- coding: utf-8 -*-
"""任务1-批次14: 12槽初始化 (sub_3566A70 / sub_3604530)"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_t1_b14.txt"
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

w("########## A. 12 槽初始化候选 ##########")
w("")
decompile("sub_3566A70", 0x3566A70)
w("")
decompile("sub_3604530", 0x3604530)

w("")
w("########## B. 搜索 dword_41D8C58 全区域引用 (0x41D8C40-0x41D9000 段) ##########")
w("")
for addr in range(0x41D8C40, 0x41D9000, 4):
    xr_list = [x for x in idautils.XrefsTo(addr)]
    if xr_list:
        for xr in xr_list[:3]:
            w(f"  0x{addr:08X} <- 0x{xr.frm:08X} {idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

log.close()
print("DONE")
