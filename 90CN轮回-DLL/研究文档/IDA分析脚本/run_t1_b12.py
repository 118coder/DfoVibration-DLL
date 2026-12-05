# -*- coding: utf-8 -*-
"""任务1-批次12: dstr 表加载链 (sub_2C65260 + sub_303E3A0 + 相关)"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_t1_b12.txt"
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

w("########## A. dstr 表初始化 sub_2C65260 ##########")
w("")
decompile("sub_2C65260", 0x2C65260)

w("")
w("########## B. 查表 sub_303E3A0 ##########")
w("")
decompile("sub_303E3A0", 0x303E3A0)

w("")
w("########## C. dword_42D43D4 写入者 (表对象) ##########")
w("")
for xr in idautils.XrefsTo(0x42D43D4):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

w("")
w("########## D. 'dstr' / 'dstr.dat' 字符串 ##########")
w("")
for seg in idautils.Segments():
    seg_bytes = ida_bytes.get_bytes(seg, idc.get_segm_end(seg) - seg)
    if not seg_bytes:
        continue
    for kw in [b"dstr", b"dstr.dat", b"DSTR", b"SC01"]:
        start = 0
        while True:
            i = seg_bytes.find(kw, start)
            if i < 0:
                break
            ea = seg + i
            w(f"  '{kw.decode()}' @ 0x{ea:08X} xrefs:")
            for xr in idautils.XrefsTo(ea):
                w(f"    0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
            start = i + 1

log.close()
print("DONE")
