# -*- coding: utf-8 -*-
"""查 sub_19F4C10 调用者 + sub_1CA90A0 反编译, 澄清 n2500[5747] 是击杀还是技能"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_kill_sem.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def xrefs_to(addr, label, limit=30):
    w(f"===== {label} (0x{addr:X}) xref =====")
    n = 0
    for x in idautils.XrefsTo(addr, 0):
        fn = ida_funcs.get_func_name(x.frm)
        w(f"  @ 0x{x.frm:X} in {fn}")
        n += 1
        if n > limit:
            w("  ..."); break
    w(f"  total={n}")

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

xrefs_to(0x19F4C10, "sub_19F4C10")
w("")
decompile("sub_1CA90A0 (击杀包装)", 0x1CA90A0)

log.close()
print("DONE")
