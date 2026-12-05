# -*- coding: utf-8 -*-
"""朝向字段: sub_1D52A00 调用者 + sub_2EA4270 反编译"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_face2.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def decompile(fn, addr, maxlines=80):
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

w("##### sub_1D52A00 (位置X getter) 调用者 #####")
n = 0
for x in idautils.XrefsTo(0x1D52A00, 0):
    fn = ida_funcs.get_func_name(x.frm)
    w(f"  @ 0x{x.frm:X} in {fn}")
    n += 1
    if n > 20:
        w("  ..."); break
w(f"  total={n}")

w("")
w("##### sub_2EA4270 (伤害对象状态检查) 反编译 #####")
decompile("sub_2EA4270", 0x2EA4270, 80)

w("")
w("##### sub_1D2E080 里 vtable+1964 目标 (伤害类型?) #####")
# sub_1D2E080: return (*(a1 + 1964))(a1) —— 攻击者 vtable+1964
w("  (见 sub_1D2E080 反编译: vtable+1964 返回值 = 伤害类型标记)")

log.close()
print("DONE")
