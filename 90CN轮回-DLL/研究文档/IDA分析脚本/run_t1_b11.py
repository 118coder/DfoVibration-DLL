# -*- coding: utf-8 -*-
"""任务1-批次11: 目标列表消费者与构建者"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_t1_b11.txt"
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

def xrefs(addr, name, limit=30):
    w(f"--- xrefs of {name} ---")
    cnt = 0
    for xr in idautils.XrefsTo(addr):
        w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
        cnt += 1
        if cnt >= limit:
            break

w("########## A. sub_1A85380 (有目标检查消费者) ##########")
w("")
decompile("sub_1A85380", 0x1A85380)
w("")
xrefs(0x1A85380, "sub_1A85380", 20)

w("")
w("########## B. sub_1B791C0 (5次 sub_2C86E40) ##########")
w("")
decompile("sub_1B791C0", 0x1B791C0)
w("")
xrefs(0x1B791C0, "sub_1B791C0", 20)

w("")
w("########## C. sub_16D59F0 (sub_1CE64E0 调用者) ##########")
w("")
decompile("sub_16D59F0", 0x16D59F0)

w("")
w("########## D. sub_E010E0 (sub_2C86E40 用户, 飘字?) ##########")
w("")
decompile("sub_E010E0", 0xE010E0)

log.close()
print("DONE")
