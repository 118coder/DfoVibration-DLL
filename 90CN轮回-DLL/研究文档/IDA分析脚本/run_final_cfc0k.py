# -*- coding: utf-8 -*-
"""第十一轮: 槽触发端 sub_1E2EB00/1E2FCF0/1E31C70 + 击杀函数调用链 sub_1CA90A0"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_final_cfc0k.txt"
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

w("########## A. 槽触发端 (最终击杀候选) ##########")
w("")
decompile("sub_1E2EB00 (评分点公式唯一调用者+3槽)", 0x1E2EB00)
w("")
decompile("sub_1E2FCF0 (槽状态消费/渲染)", 0x1E2FCF0)
w("")
decompile("sub_1E31C70 (槽触发)", 0x1E31C70)

w("")
w("########## B. 击杀处理调用链 ##########")
w("")
decompile("sub_1CA90A0 (sub_1D1E9F0 调用者)", 0x1CA90A0)
w("")
w("--- 0x0399D8A0 (sub_1D1E9F0 vtable 槽) 归属 ---")
# 找出 0x399D8A0 属于哪个 vtable (从函数指针反查其引用)
for xr in idautils.XrefsTo(0x399D8A0):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
w("--- 0x399D8A0 附近 vtable 结构 (前后 20 项) ---")
for i in range(-20, 21):
    ea = 0x399D8A0 + 4 * i
    v = idaapi.get_dword(ea)
    if v:
        w(f"  [{i:+3d}] 0x{ea:08X} -> 0x{v:08X} {idc.get_func_name(v)}")

w("")
w("########## C. sub_1E2EB00 / sub_1E2FCF0 / sub_1E31C70 调用者 ##########")
w("")
for addr, name in [(0x1E2EB00, "sub_1E2EB00"), (0x1E2FCF0, "sub_1E2FCF0"), (0x1E31C70, "sub_1E31C70")]:
    w(f"--- xrefs of {name} ---")
    for xr in idautils.XrefsTo(addr):
        w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
    w("")

log.close()
print("DONE")
