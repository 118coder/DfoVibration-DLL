# -*- coding: utf-8 -*-
"""背击判定: sub_1410CA0 + sub_1C2BD50 反编译"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_410ca0.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def decompile(fn, addr, maxlines=100):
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

decompile("sub_1410CA0 (受击检查)", 0x1410CA0, 80)
w("")
decompile("sub_1C2BD50 (攻击检查)", 0x1C2BD50, 80)
w("")
decompile("sub_1D33370 (特殊状态)", 0x1D33370, 80)
w("")
decompile("sub_1CC6990 (伤害检查)", 0x1CC6990, 80)

log.close()
print("DONE")
