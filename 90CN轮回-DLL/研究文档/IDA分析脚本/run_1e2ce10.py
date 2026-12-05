# -*- coding: utf-8 -*-
"""评分浮字绘制 sub_1E2CE10 反编译 (找破招/背击读取)"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_1e2ce10.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

try:
    f = ida_funcs.get_func(0x1E2CE10)
    if f:
        cf = ida_hexrays.decompile(f)
        s = str(cf) if cf else "  failed"
        lines = s.split("\n")
        w(f"  (total {len(lines)} lines)")
        for l in lines[:200]:
            w(l)
    else:
        w("  no func")
except Exception as e:
    w(f"  err {e}")

log.close()
print("DONE")
