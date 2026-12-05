# -*- coding: utf-8 -*-
"""第十轮: 击杀计数 n2500[5747] 增量者调用链 (最终击杀路径)"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_final_cfc0j.txt"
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

w("########## A. n2500[5747] 增量者 ##########")
w("")
for fn, addr in [("sub_1CB60F0 (读)", 0x1CB60F0), ("sub_1CB6100 (inc)", 0x1CB6100),
                 ("sub_1CB6170 (add)", 0x1CB6170), ("sub_1CB84F0 (mov)", 0x1CB84F0),
                 ("sub_1D1E9F0 (inc)", 0x1D1E9F0), ("sub_1DD9960 (事件14 发送)", 0x1DD9960)]:
    decompile(fn, addr)
    w("")
    w(f"--- xrefs of {fn} ---")
    for xr in idautils.XrefsTo(addr):
        w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
    w("")

w("")
w("########## B. 最终击杀相关: 阶段结束/清场 ##########")
w("")
w("--- sub_1DACC40 (帧tick 调用者) ---")
for xr in idautils.XrefsTo(0x1DACC40):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
w("")
w("--- sub_1DA1590 (sub_1DACC40 内每秒调) ---")
decompile("sub_1DA1590", 0x1DA1590)

log.close()
print("DONE")
