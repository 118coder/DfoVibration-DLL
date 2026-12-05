# -*- coding: utf-8 -*-
"""最终击杀探索2: 死亡列表 + 死亡类型语义"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_finalkill2.txt"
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

w("########## A. sub_C4B6E0 (死亡列表持有者) ##########")
w("")
decompile("sub_C4B6E0", 0xC4B6E0)

w("")
w("########## B. 死亡列表 188字节项结构: sub_C4B4C0 / sub_C4B380 ##########")
w("")
decompile("sub_C4B4C0", 0xC4B4C0)
w("")
decompile("sub_C4B380", 0xC4B380)

log.close()
print("DONE")
