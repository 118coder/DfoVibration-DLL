# -*- coding: utf-8 -*-
"""找背击/破招判定: 搜索朝向 getter + 受击状态 + 伤害结算链"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_face.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def decompile(fn, addr, maxlines=150):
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

def xrefs_to(addr, label, limit=15):
    w(f"===== {label} (0x{addr:X}) xref =====")
    n = 0
    for x in idautils.XrefsTo(addr, 0):
        fn = ida_funcs.get_func_name(x.frm)
        w(f"  @ 0x{x.frm:X} in {fn}: {idc.GetDisasm(x.frm)}")
        n += 1
        if n > limit:
            w("  ..."); break
    w(f"  total={n}")

w("##### 1. sub_1D52A00 (位置/朝向 getter?) 反编译 #####")
decompile("sub_1D52A00", 0x1D52A00)

w("")
w("##### 2. sub_1D52A10 反编译 #####")
decompile("sub_1D52A10", 0x1D52A10)

w("")
w("##### 3. sub_1E2BCB0 (槽显示) xref #####")
xrefs_to(0x1E2BCB0, "sub_1E2BCB0")

log.close()
print("DONE")
