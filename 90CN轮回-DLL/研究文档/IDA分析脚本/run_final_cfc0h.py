# -*- coding: utf-8 -*-
"""第八轮: 评价文字 blob 导出 + 解密算法 sub_2C64C90"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs, ida_bytes

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_final_cfc0h.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("########## 评价文字 blob 导出 ##########")
w("")
addrs = [0x2A5D5400, 0x2A5F5400, 0x2A4A5400, 0x2A5E5400, 0x2A485400,
         0x2A425400, 0x2A595400, 0x2A4C5400, 0x2A5D5400, 0x2A5F5400, 0x2A415400]
seen = set()
for a in addrs:
    if a in seen:
        continue
    seen.add(a)
    b = ida_bytes.get_bytes(a, 96)
    w(f"--- 0x{a:08X} ---")
    if b:
        w("  " + b.hex(" "))
        # 尝试按 UTF-16LE 直接读
        try:
            s = b.decode("utf-16-le", errors="replace")
            w("  utf16: " + repr(s[:40]))
        except Exception:
            pass
    else:
        w("  (无法读取)")

w("")
w("########## 解密算法 sub_2C64C90 ##########")
w("")
for fn, addr in [("sub_2C64C90", 0x2C64C90), ("sub_2C64F40", 0x2C64F40)]:
    w(f"===== {fn} (0x{addr:X}) =====")
    try:
        f = ida_funcs.get_func(addr)
        if f:
            cf = ida_hexrays.decompile(f)
            w(str(cf) if cf else "  (decompile failed)")
        else:
            w("  (no function)")
    except Exception as e:
        w(f"  (error {e})")
    w("")

log.close()
print("DONE")
