# -*- coding: utf-8 -*-
"""任务3-批次2: [shake screen] 解析点 sub_1CF64D0 / sub_218D5B0"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_t3_b2.txt"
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

w("########## A. sub_1CF64D0 ([shake screen] 解析1) ##########")
w("")
decompile("sub_1CF64D0", 0x1CF64D0)
w("")
w("--- xrefs ---")
for xr in idautils.XrefsTo(0x1CF64D0):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

w("")
w("########## B. sub_218D5B0 ([shake screen] 解析2) ##########")
w("")
decompile("sub_218D5B0", 0x218D5B0)
w("")
w("--- xrefs ---")
for xr in idautils.XrefsTo(0x218D5B0):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

w("")
w("########## C. 相机对象 setter sub_ACF6B0 ##########")
w("")
decompile("sub_ACF6B0", 0xACF6B0)
w("")
w("--- xrefs of sub_ACF6B0 (前20) ---")
cnt = 0
for xr in idautils.XrefsTo(0xACF6B0):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
    cnt += 1
    if cnt >= 20:
        break

log.close()
print("DONE")
