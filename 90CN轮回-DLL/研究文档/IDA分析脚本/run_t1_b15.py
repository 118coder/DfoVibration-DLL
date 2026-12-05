# -*- coding: utf-8 -*-
"""任务1-批次15: sub_1E2F630 槽构造函数"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_t1_b15.txt"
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

w("########## sub_1E2F630 (12槽构造) ##########")
w("")
decompile("sub_1E2F630", 0x1E2F630)
w("")
w("--- xrefs of sub_1E2F630 ---")
for xr in idautils.XrefsTo(0x1E2F630):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

w("")
w("########## 相关: sub_1E270D0 (槽析构) + sub_1E2F630 引用文字 key 检查 ##########")
w("")
decompile("sub_1E270D0", 0x1E270D0)

log.close()
print("DONE")
