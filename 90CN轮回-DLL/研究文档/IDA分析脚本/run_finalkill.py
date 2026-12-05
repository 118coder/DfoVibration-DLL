# -*- coding: utf-8 -*-
"""最终击杀探索: 死亡链 sub_1D00520/sub_2AA1320 + 击杀计数字段"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_finalkill.txt"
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

w("########## A. sub_1D00520 调用者 (死亡回调 vtable 槽) ##########")
w("")
w("--- sub_1D00520 xrefs (前30) ---")
cnt = 0
for xr in idautils.XrefsTo(0x1D00520):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
    cnt += 1
    if cnt >= 30:
        break

w("")
w("########## B. sub_2AA1320 死亡管理器 this 是谁 (谁持有 188字节死亡列表) ##########")
w("")
w("--- sub_2AA1320 xrefs ---")
for xr in idautils.XrefsTo(0x2AA1320):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

w("")
w("########## C. 击杀计数: sub_1CB7310 事件149 的完整语义 ##########")
w("")
decompile("sub_1CB7310 (事件149)", 0x1CB7310)
w("")
decompile("sub_1CB7300 (+6559 写)", 0x1CB7300)

w("")
w("########## D. 谁调用 sub_1CB7300 (设置城镇区域=击杀标记?) ##########")
w("")
for xr in idautils.XrefsTo(0x1CB7300):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

log.close()
print("DONE")
