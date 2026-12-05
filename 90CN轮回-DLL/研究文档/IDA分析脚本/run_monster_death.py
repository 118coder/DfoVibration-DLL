# -*- coding: utf-8 -*-
"""怪物死亡采集点定位: sub_1D1E9F0/sub_1CA90A0/0x7884C0 + n2500[5747]写入者"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_monster_death.txt"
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
        w(str(cf) if cf else "  (decompile failed)")
    except Exception as e:
        w(f"  (error {e})")

def xrefs_to(addr, label):
    w(f"===== {label} (0x{addr:X}) 调用者 =====")
    n = 0
    for x in idautils.XrefsTo(addr, 0):
        fn = ida_funcs.get_func_name(x.frm)
        w(f"  @ 0x{x.frm:X} in {fn}")
        n += 1
        if n > 40:
            w("  ...(truncated)")
            break
    w(f"  total={n}")

w("##### 1. sub_1D1E9F0 (击杀处理, 之前认为 n2500[5747]++) #####")
decompile("sub_1D1E9F0", 0x1D1E9F0)

w("")
w("##### 2. sub_1CA90A0 (击杀包装) 调用者 #####")
xrefs_to(0x1CA90A0, "sub_1CA90A0")

w("")
w("##### 3. sub_1D1E9F0 调用者 #####")
xrefs_to(0x1D1E9F0, "sub_1D1E9F0")

w("")
w("##### 4. HOOK_ON_TARGET_DIE (0x7884C0) 反编译 #####")
decompile("sub_7884C0 (HOOK_ON_TARGET_DIE)", 0x7884C0)

log.close()
print("DONE")
