# -*- coding: utf-8 -*-
"""查 sub_1E26F00/sub_1E26930 的调用者 (是否技能释放路径)"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_callers.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def decompile(fn, addr, maxlines=120):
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

def xrefs_to(addr, label, limit=20):
    w(f"===== {label} (0x{addr:X}) xref =====")
    n = 0
    for x in idautils.XrefsTo(addr, 0):
        fn = ida_funcs.get_func_name(x.frm)
        w(f"  @ 0x{x.frm:X} in {fn}: {idc.GetDisasm(x.frm)}")
        n += 1
        if n > limit:
            w("  ..."); break
    w(f"  total={n}")

w("##### 1. sub_2B2E5B0 (sub_1E26F00 调用者) 反编译 #####")
decompile("sub_2B2E5B0", 0x2B2E5B0)

w("")
w("##### 2. sub_11AF490 (sub_1E26930 调用者) 反编译 #####")
decompile("sub_11AF490", 0x11AF490)

w("")
w("##### 3. sub_27951B0 (sub_1E26930 调用者) xref #####")
xrefs_to(0x27951B0, "sub_27951B0")

log.close()
print("DONE")
