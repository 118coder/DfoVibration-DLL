# -*- coding: utf-8 -*-
"""查技能区直接写相机震屏字段的函数 (Omnislay 震屏路径?)"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_skillshake.txt"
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

def xrefs_to(addr, label, limit=10):
    w(f"===== {label} (0x{addr:X}) xref =====")
    n = 0
    for x in idautils.XrefsTo(addr, 0):
        fn = ida_funcs.get_func_name(x.frm)
        w(f"  @ 0x{x.frm:X} in {fn}: {idc.GetDisasm(x.frm)}")
        n += 1
        if n > limit:
            w("  ..."); break
    w(f"  total={n}")

w("##### 1. sub_7ACB10 反编译 #####")
decompile("sub_7ACB10", 0x7ACB10)

w("")
w("##### 2. sub_9B40A0 反编译 #####")
decompile("sub_9B40A0", 0x9B40A0)

w("")
w("##### 3. sub_7B6870 反编译 #####")
decompile("sub_7B6870", 0x7B6870)

w("")
w("##### 4. sub_9C6BC0 反编译 #####")
decompile("sub_9C6BC0", 0x9C6BC0)

log.close()
print("DONE")
