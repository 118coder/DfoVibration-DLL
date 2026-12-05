# -*- coding: utf-8 -*-
"""确认暴击特写来源: sub_1CB80A0 + 各调用者返回地址分类"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_shake_classify.txt"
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

w("########## A. sub_1CB80A0 (击杀家族, 调 sub_1E25540) ##########")
w("")
decompile("sub_1CB80A0", 0x1CB80A0)

w("")
w("########## B. sub_1E25540 全部调用点 (返回地址精确列表) ##########")
w("")
for xr in idautils.XrefsTo(0x1E25540):
    fn = idc.get_func_name(xr.frm)
    w(f"  ret=0x{xr.frm:08X} func={fn}")

log.close()
print("DONE")
