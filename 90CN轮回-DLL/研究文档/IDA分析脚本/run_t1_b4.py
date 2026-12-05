# -*- coding: utf-8 -*-
"""任务1-批次4: sub_19F4C10 + sub_1CEAD00 + 击杀语义"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_t1_b4.txt"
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

def xrefs(addr, name, limit=30):
    w(f"--- xrefs of {name} (前{limit}) ---")
    cnt = 0
    for xr in idautils.XrefsTo(addr):
        w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
        cnt += 1
        if cnt >= limit:
            break

w("########## A. sub_19F4C10 (sub_1CA90A0 调用者) ##########")
w("")
decompile("sub_19F4C10", 0x19F4C10)
w("")
xrefs(0x19F4C10, "sub_19F4C10")

w("")
w("########## B. sub_1CEAD00 (n99 击杀类型检查) ##########")
w("")
decompile("sub_1CEAD00", 0x1CEAD00)
w("")
xrefs(0x1CEAD00, "sub_1CEAD00")

w("")
w("########## C. sub_1CF2A50 (命中处理核心) ##########")
w("")
decompile("sub_1CF2A50", 0x1CF2A50)

w("")
w("########## D. sub_1C98F50 / sub_1E1B770 (击杀包装附带) ##########")
w("")
decompile("sub_1C98F50", 0x1C98F50)
w("")
decompile("sub_1E1B770", 0x1E1B770)

log.close()
print("DONE")
