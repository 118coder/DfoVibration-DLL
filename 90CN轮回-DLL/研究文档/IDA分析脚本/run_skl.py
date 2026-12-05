# -*- coding: utf-8 -*-
"""SKL 词条震屏真相: sub_7120D0 角色 + flt_36B1D88 语义 + 技能震屏参数字段"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_skl.txt"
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

w("########## A. sub_7120D0 (是否通用动画事件处理) ##########")
w("")
decompile("sub_7120D0", 0x7120D0)

w("")
w("########## B. flt_36B1D88 / flt_366B6C8 值 ##########")
w("")
w(f"  flt_36B1D88 = {idaapi.get_float(0x36B1D88) if idaapi.get_dword(0x36B1D88) else '?'}")
w(f"  flt_366B6C8 = {idaapi.get_float(0x366B6C8) if idaapi.get_dword(0x366B6C8) else '?'}")

w("")
w("########## C. sub_1B91D00 (技能+0xCC 读取, 震屏强度?) ##########")
w("")
decompile("sub_1B91D00", 0x1B91D00)

log.close()
print("DONE")
