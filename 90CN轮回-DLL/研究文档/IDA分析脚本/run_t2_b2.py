# -*- coding: utf-8 -*-
"""任务2-批次2: 死亡回包链 (sub_2AA1650 / sub_1D00520 / sub_C4B6E0)"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_t2_b2.txt"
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

w("########## A. sub_2AA1650 (网络死亡处理) ##########")
w("")
decompile("sub_2AA1650", 0x2AA1650)
w("")
w("--- xrefs ---")
for xr in idautils.XrefsTo(0x2AA1650):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

w("")
w("########## B. sub_1D00520 ##########")
w("")
decompile("sub_1D00520", 0x1D00520)

w("")
w("########## C. sub_C4B6E0 ##########")
w("")
decompile("sub_C4B6E0", 0xC4B6E0)

log.close()
print("DONE")
