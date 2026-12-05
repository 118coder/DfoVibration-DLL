# -*- coding: utf-8 -*-
"""背击/破招判定: sub_1D2DFE0 + sub_1D2E080 反编译"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_d2dfe0.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def decompile(fn, addr, maxlines=120):
    w(f"===== {fn} (0x{addr:X}) =====")
    try:
        f = ida_funcs.get_func(addr)
        if f is None:
            w("  (no function)"); return
        cf = ida_hexrays.decompile(f)
        s = str(cf) if cf else "  failed"
        for l in s.split("\n")[:maxlines]:
            w(l)
    except Exception as e:
        w(f"  err {e}")

decompile("sub_1D2DFE0 (判定1)", 0x1D2DFE0, 100)
w("")
decompile("sub_1D2E080 (判定2)", 0x1D2E080, 100)

log.close()
print("DONE")
