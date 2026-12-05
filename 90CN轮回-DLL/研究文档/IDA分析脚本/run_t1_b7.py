# -*- coding: utf-8 -*-
"""任务1-批次7: sub_1CB7300 / sub_1CEAE20 / 0x6228 读取者"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_t1_b7.txt"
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
    w(f"--- xrefs of {name} ---")
    cnt = 0
    for xr in idautils.XrefsTo(addr):
        w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
        cnt += 1
        if cnt >= limit:
            break

w("########## A. +6559 写入者/读取者 ##########")
w("")
decompile("sub_1CB7300 (+6559 写入)", 0x1CB7300)
w("")
xrefs(0x1CB7300, "sub_1CB7300")
w("")
decompile("sub_1CEAE20 (+6559 读取)", 0x1CEAE20)
w("")
xrefs(0x1CEAE20, "sub_1CEAE20")

w("")
w("########## B. +0x6228 列表读取者 ##########")
w("")
decompile("sub_1CB5430", 0x1CB5430)
w("")
decompile("sub_667450", 0x667450)
w("")
decompile("sub_1D00660", 0x1D00660)
w("")
decompile("sub_1D27010", 0x1D27010)

w("")
w("########## C. sub_1CEAD00 里容器 (this+6282*4+4888) 的初始化: 找 0x1318+0x1318 相关 ##########")
w("")
w("(this+6282 偏移=25128, 容器内+4888/+4892 = 列表, 每项20字节)")
w("--- sub_1CEAD00 完整再确认 ---")
decompile("sub_1CEAD00 (再反编译)", 0x1CEAD00)

log.close()
print("DONE")
