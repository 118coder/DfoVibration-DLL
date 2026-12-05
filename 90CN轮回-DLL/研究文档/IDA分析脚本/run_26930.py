# -*- coding: utf-8 -*-
"""查 sub_1E26930 / sub_1E26F00 (第四震屏路径 setter) 反编译 + 调用者"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_26930.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def decompile(fn, addr):
    w(f"===== {fn} (0x{addr:X}) =====")
    try:
        f = ida_funcs.get_func(addr)
        if f is None:
            w("  (no function)"); return
        cf = ida_hexrays.decompile(f)
        w(str(cf) if cf else "  failed")
    except Exception as e:
        w(f"  err {e}")

def xrefs_to(addr, label, limit=30):
    w(f"===== {label} (0x{addr:X}) xref =====")
    n = 0
    for x in idautils.XrefsTo(addr, 0):
        fn = ida_funcs.get_func_name(x.frm)
        w(f"  @ 0x{x.frm:X} in {fn}: {idc.GetDisasm(x.frm)}")
        n += 1
        if n > limit:
            w("  ..."); break
    w(f"  total={n}")

decompile("sub_1E26930", 0x1E26930)
w("")
xrefs_to(0x1E26930, "sub_1E26930")
w("")
decompile("sub_1E26F00", 0x1E26F00)
w("")
xrefs_to(0x1E26F00, "sub_1E26F00")

log.close()
print("DONE")
