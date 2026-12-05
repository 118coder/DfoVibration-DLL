# -*- coding: utf-8 -*-
"""怪物死亡信号: sub_1CB80A0 (击杀家族) 调用链 + sub_1C58AC0 (受击处理) 死亡分支"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_death3.txt"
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

w("##### 1. sub_1CB80A0 (击杀家族/暴击特写) 调用者 #####")
xrefs_to(0x1CB80A0, "sub_1CB80A0")

w("")
w("##### 2. sub_1CB80A0 反编译 #####")
decompile("sub_1CB80A0", 0x1CB80A0)

w("")
w("##### 3. sub_1C58AC0 (受击/命中处理) 反编译 #####")
decompile("sub_1C58AC0", 0x1C58AC0)

log.close()
print("DONE")
