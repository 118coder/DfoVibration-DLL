# -*- coding: utf-8 -*-
"""任务2-批次1: S0/0026 死亡投影 reader 定位"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs, ida_bytes

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_t2_b1.txt"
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

w("########## A. 搜索 S0/ 开头的 reader 字符串 (opcode 相关) ##########")
w("")
found = []
for seg in idautils.Segments():
    seg_bytes = ida_bytes.get_bytes(seg, idc.get_segm_end(seg) - seg)
    if not seg_bytes:
        continue
    start = 0
    while True:
        i = seg_bytes.find(b"S0/0026", start)
        if i < 0:
            break
        ea = seg + i
        w(f"  'S0/0026' @ 0x{ea:08X}")
        for xr in idautils.XrefsTo(ea):
            w(f"    xref 0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
        start = i + 1
        found.append(ea)
if not found:
    w("  (无 S0/0026 明文)")

w("")
w("########## B. 找死亡投影处理: sub_1E9F170 通知 + 怪物死亡链 ##########")
w("")
w("--- sub_1E9F170 的 this (a1) 来源: 谁调 sub_1C58AC0 ---")
for xr in idautils.XrefsTo(0x1C58AC0):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
    if xr.frm > 0x2000000:
        break

w("")
w("########## C. 2Axxxxx 网络处理区: sub_2AA1320 (sub_1CEAE20 调用者) ##########")
w("")
decompile("sub_2AA1320", 0x2AA1320)
w("")
w("--- sub_2AA1320 xrefs ---")
for xr in idautils.XrefsTo(0x2AA1320):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

log.close()
print("DONE")
