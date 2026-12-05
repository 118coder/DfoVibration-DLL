# -*- coding: utf-8 -*-
"""怪物死亡真实信号: sub_136B340 (死亡路径) + sub_1DD9AF0 (击杀记录) + 0x36BE428 vtable 归属"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_death2.txt"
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

w("##### 1. sub_136B340 (死亡路径) 调用者 #####")
xrefs_to(0x136B340, "sub_136B340")

w("")
w("##### 2. sub_136B340 反编译 #####")
decompile("sub_136B340", 0x136B340)

w("")
w("##### 3. sub_1DD9AF0 (击杀记录累加) 反编译 #####")
decompile("sub_1DD9AF0", 0x1DD9AF0)

w("")
w("##### 4. vtable 0x36BE428 归属 (OnTargetDie 所在 vtable) #####")
# 查谁引用 0x36BE428 (vtable 地址被当作对象 vtable 的引用点)
xrefs_to(0x36BE428, "vtable 0x36BE428")

log.close()
print("DONE")
