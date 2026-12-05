# -*- coding: utf-8 -*-
"""评分事件类型: sub_1DD72C0 反编译"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_1dd72c0.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

try:
    f = ida_funcs.get_func(0x1DD72C0)
    if f:
        cf = ida_hexrays.decompile(f)
        s = str(cf) if cf else "  failed"
        lines = s.split("\n")
        w(f"  (total {len(lines)} lines)")
        for l in lines[:150]:
            w(l)
    else:
        w("  no func")
except Exception as e:
    w(f"  err {e}")

log.close()
print("DONE")
