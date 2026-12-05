# -*- coding: utf-8 -*-
"""任务1-批次13: sub_2C65180 (dstr 加载) 完整反编译"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_t1_b13.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def decompile(fn, addr):
    w(f"===== {fn} (0x{addr:X}) =====")
    try:
        f = ida_funcs.get_func(addr)
        if f is None:
            w("  (no function)")
            return
        cf = ida_hexrays.decompile(f)
        w(str(cf) if cf else "  (decompile failed)")
    except Exception as e:
        w(f"  (error {e})")

w("########## sub_2C65180 (dstr 加载) ##########")
w("")
decompile("sub_2C65180", 0x2C65180)

w("")
w("########## sub_2C65180 xrefs ##########")
w("")
for xr in idautils.XrefsTo(0x2C65180):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

w("")
w("########## 0x03DC346B 'dstr' 上下文 (前 128 字节) ##########")
w("")
for ea in range(0x3DC3430, 0x3DC34C0, 16):
    b = ida_bytes.get_bytes(ea, 16)
    w(f"  0x{ea:08X}: {b.hex(' ') if b else ''}")

log.close()
print("DONE")
