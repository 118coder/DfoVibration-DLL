# -*- coding: utf-8 -*-
"""任务1-批次10: 目标列表填充者 2D6xxxx + sub_FA59F0 + 1CE6430/64E0调用者"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_t1_b10.txt"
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

def xrefs(addr, name, limit=40):
    w(f"--- xrefs of {name} ---")
    cnt = 0
    for xr in idautils.XrefsTo(addr):
        w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
        cnt += 1
        if cnt >= limit:
            break

w("########## A. 目标列表填充者 (2D6xxxx) ##########")
w("")
decompile("sub_2D63B40 (+4884 写)", 0x2D63B40)
w("")
decompile("sub_2D63680", 0x2D63680)
w("")
decompile("sub_2D636D0", 0x2D636D0)
w("")
decompile("sub_2D63740 (邻居)", 0x2D63740)

w("")
w("########## B. sub_FA59F0 (当前目标?) ##########")
w("")
decompile("sub_FA59F0", 0xFA59F0)
w("")
xrefs(0xFA59F0, "sub_FA59F0", 20)

w("")
w("########## C. sub_1CE6430 / sub_1CE64E0 调用者 ##########")
w("")
xrefs(0x1CE6430, "sub_1CE6430")
w("")
xrefs(0x1CE64E0, "sub_1CE64E0")

log.close()
print("DONE")
