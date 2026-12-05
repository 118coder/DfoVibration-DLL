# -*- coding: utf-8 -*-
"""查 sub_F20BF0 (死亡处理) + sub_F212A0 (死亡前置) 调用者与语义"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_f20bf0.txt"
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

w("##### 1. sub_F20BF0 (死亡处理?) xref #####")
xrefs_to(0xF20BF0, "sub_F20BF0")

w("")
w("##### 2. sub_F20BF0 反编译 #####")
decompile("sub_F20BF0", 0xF20BF0)

w("")
w("##### 3. sub_F212A0 (死亡前置) xref #####")
xrefs_to(0xF212A0, "sub_F212A0")

log.close()
print("DONE")
