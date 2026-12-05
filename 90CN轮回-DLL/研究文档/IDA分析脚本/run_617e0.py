# -*- coding: utf-8 -*-
"""背击/破招判定: sub_1CF5F30 + sub_1C617E0 (受击路径) 反编译"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_617e0.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def decompile(fn, addr, maxlines=250):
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

decompile("sub_1CF5F30", 0x1CF5F30, 200)

log.close()
print("DONE")
