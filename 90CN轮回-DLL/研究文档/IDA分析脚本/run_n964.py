# -*- coding: utf-8 -*-
"""确认 n964 玩家位置布局 + sub_1EA3550"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs, ida_bytes

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_n964.txt"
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

w("########## A. sub_1EA3550 (n964 访问) ##########")
w("")
decompile("sub_1EA3550", 0x1EA3550)

w("")
w("########## B. n964 (0x418A458) 数据区 ##########")
w("")
for i in range(8):
    ea = 0x418A458 + 4 * i
    v = idaapi.get_dword(ea)
    w(f"  n964+{4*i:02X} = 0x{v:08X}")

w("")
w("########## C. sub_1E3B7D0 里 n964 写入上下文 ##########")
w("")
# 直接看 0x1E3B8E0-0x1E3B950 汇编
for ea in range(0x1E3B8D0, 0x1E3B950):
    d = idc.GetDisasm(ea)
    if d:
        w(f"  0x{ea:08X}: {d}")

log.close()
print("DONE")
