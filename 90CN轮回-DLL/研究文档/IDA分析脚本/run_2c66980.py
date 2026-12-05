# -*- coding: utf-8 -*-
"""评分事件计数器: sub_2C66980 (加密读) + 调用者"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_2c66980.txt"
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

decompile("sub_2C66980 (加密读)", 0x2C66980, 60)

w("")
w("##### sub_2C66980 调用者 (前 25) #####")
n = 0
for x in idautils.XrefsTo(0x2C66980, 0):
    fn = ida_funcs.get_func_name(x.frm)
    w(f"  @ 0x{x.frm:X} in {fn}")
    n += 1
    if n > 25:
        w("  ..."); break
w(f"  total={n}")

log.close()
print("DONE")
