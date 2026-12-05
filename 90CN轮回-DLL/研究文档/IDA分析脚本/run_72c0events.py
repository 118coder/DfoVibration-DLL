# -*- coding: utf-8 -*-
"""所有 sub_1DD72C0 调用点的事件类型 (反编译提取)"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_72c0events.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

CALLERS = [0x1C617E0, 0x1D17690, 0x1DD8D40, 0x1DD9180, 0x1DD93B0, 0x1DD9590,
           0x1DD97D0, 0x1DD9960, 0x1F439E0, 0x1F47280, 0x276D580, 0x2BA3730]

for addr in CALLERS:
    try:
        f = ida_funcs.get_func(addr)
        if not f:
            continue
        cf = ida_hexrays.decompile(f)
        s = str(cf) if cf else ""
        lines = s.split("\n")
        for i, l in enumerate(lines):
            if "1DD72C0" in l:
                w(f"### {ida_funcs.get_func_name(addr)} (0x{addr:X}) 行{i}: {l.strip()}")
                # 输出前 6 行 (参数来源)
                for j in range(max(0, i-6), i):
                    w(f"    {lines[j].strip()}")
                w("")
    except Exception as e:
        w(f"  err {addr}: {e}")

log.close()
print("DONE")
