# -*- coding: utf-8 -*-
"""定位安全采集点: 玩家位置字段 + 相机定时器 + vtable+2700 验证"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs, ida_bytes

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_cam2.txt"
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

w("########## A. sub_1D548B0 (+16060 写入者) ##########")
w("")
decompile("sub_1D548B0", 0x1D548B0)
w("")
w("--- xrefs ---")
for xr in idautils.XrefsTo(0x1D548B0):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

w("")
w("########## B. sub_1DA1750 (sub_1D52A00 调用者) ##########")
w("")
decompile("sub_1DA1750", 0x1DA1750)
w("")
w("--- xrefs of sub_1DA1750 ---")
for xr in idautils.XrefsTo(0x1DA1750):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

w("")
w("########## C. sub_2C6E040 (定时器剩余) 签名确认 ##########")
w("")
decompile("sub_2C6E040", 0x2C6E040)

w("")
w("########## D. n964 (0x418A458) 玩家位置缓存 ##########")
w("")
ea = idc.get_name_ea_simple("n964")
w(f"n964 = 0x{ea:X}")
w("--- n964 xrefs (写者) ---")
for xr in idautils.XrefsTo(ea):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

w("")
w("########## E. n2500 vtable+2700 槽内容 (确认是位置 getter 还是别的) ##########")
w("")
# 玩家 vtable 在运行时才知道, 但可以从 sub_1DA1590 确认 v9 类型
# 搜所有 "0A8Ch" (=2700) 的 vtable 调用
seen = set()
for xr in idautils.XrefsTo(0x4294CE8):
    fn = idc.get_func_name(xr.frm)
    if fn in seen:
        continue
    seen.add(fn)
    f = ida_funcs.get_func(xr.frm)
    if f is None:
        continue
    for ea in range(f.start_ea, f.end_ea):
        d = idc.GetDisasm(ea)
        if "0A8Ch" in d:
            w(f"  0x{ea:08X} {fn}: {d}")

log.close()
print("DONE")
