# -*- coding: utf-8 -*-
"""最终击杀探索3: 死亡列表填充 + 死亡类型 + 事件149接收"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_finalkill3.txt"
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

w("########## A. sub_2AA1650 vtable 归属 (0x03CAEC68) ##########")
w("")
w("--- 0x03CAEC68 前后槽 ---")
for i in range(-6, 7):
    ea = 0x03CAEC68 + 4 * i
    v = idaapi.get_dword(ea)
    nm = idc.get_func_name(v) if v and v < 0x40000000 else ""
    w(f"  [{i:+3d}] 0x{ea:08X} -> 0x{v:08X} {nm}")

w("")
w("########## B. sub_2AA1650 直接调用者 (非vtable) ##########")
w("")
for xr in idautils.XrefsTo(0x2AA1650):
    if xr.frm < 0x30000000:   # 只列代码段调用
        w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

w("")
w("########## C. 死亡列表填充者: 谁写 this+80/+84 (sub_2AA1320 的容器) ##########")
w("")
# 188 字节项, 容器在 sub_2AA1320 的 this+80/+84。找 sub_2AA1320 的 this 是谁
# sub_2AA1320 由 sub_1D00520 调用: v15 = sub_2787970(ui_manager_frame_owner_global) = this
decompile("sub_2787970 (UI管理器getter?)", 0x2787970)
w("")
w("--- sub_2A21BB0 (死亡列表添加?) ---")
decompile("sub_2A21BB0", 0x2A21BB0)

log.close()
print("DONE")
