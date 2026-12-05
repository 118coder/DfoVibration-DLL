# -*- coding: utf-8 -*-
"""sub_1E24DE0 / sub_2C56xxx 的 sub_1E25540 调用参数 (是否停止/内部)"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_internal.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def decompile(fn, addr):
    w(f"===== {fn} (0x{addr:X}) =====")
    try:
        f = ida_funcs.get_func(addr)
        if f is None:
            w("  (no function)"); return
        cf = ida_hexrays.decompile(f)
        w(str(cf) if cf else "  (decompile failed)")
    except Exception as e:
        w(f"  (error {e})")

decompile("sub_1E24DE0", 0x1E24DE0)
w("")
decompile("sub_2C56CE0", 0x2C56CE0)
w("")
decompile("sub_2C56E70", 0x2C56E70)
w("")
decompile("sub_2C56F70", 0x2C56F70)

log.close()
print("DONE")
