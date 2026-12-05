# -*- coding: utf-8 -*-
"""反编译 sub_1C617E0, 搜 sub_1DD72C0 调用上下文"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_617e0_72c0.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

try:
    f = ida_funcs.get_func(0x1C617E0)
    if f:
        cf = ida_hexrays.decompile(f)
        s = str(cf) if cf else "  failed"
        lines = s.split("\n")
        w(f"  (total {len(lines)} lines)")
        # 找 sub_1DD72C0 调用附近 20 行
        for i, l in enumerate(lines):
            if "1DD72C0" in l:
                w(f"  --- 行 {i} ---")
                for j in range(max(0, i-15), min(len(lines), i+5)):
                    w(f"  {j}: {lines[j]}")
                w("")
    else:
        w("  no func")
except Exception as e:
    w(f"  err {e}")

log.close()
print("DONE")
