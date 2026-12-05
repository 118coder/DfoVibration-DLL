# -*- coding: utf-8 -*-
"""第五轮: dword_41D8C58 评价文字槽初始化 + case1/2 判定函数 + v344 汇编定位"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_final_cfc0e.txt"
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

w("########## A. dword_41D8C58 评价文字槽初始化 ##########")
w("")
w("--- xrefs to dword_41D8C58 (0x41D8C58) ---")
for xr in idautils.XrefsTo(0x41D8C58):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
w("")
w("--- xrefs to dword_41D8C80 (槽定时器) ---")
for xr in idautils.XrefsTo(0x41D8C80):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
w("")
w("--- xrefs to sub_1E2BCB0 ---")
for xr in idautils.XrefsTo(0x1E2BCB0):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
w("")
w("--- 数据段 0x41D8C58 附近 17*12 个槽内容 (文本指针) ---")
for i in range(12):
    base = 0x41D8C58 + 17 * 4 * i
    d0 = idaapi.get_dword(base)
    d1 = idaapi.get_dword(base + 4)
    w(f"  slot[{i:2d}] base=0x{base:08X} d0=0x{d0:08X} d1=0x{d1:08X}")

w("")
w("--- 文本键引用: 谁引用了 dword_39A72AC / 39A7290 / 39A72C8 / 39A732C (case12/13/10/9 文本) ---")
for g in [0x39A72AC, 0x39A7290, 0x39A72C8, 0x39A732C, 0x39A7388, 0x39A73BC, 0x39A7418, 0x39A7434]:
    xrefs = [x for x in idautils.XrefsTo(g)]
    names = [idc.get_func_name(x.frm) for x in xrefs]
    w(f"  key 0x{g:X}: {names}")

# ============ B. case1/2 判定函数 ============
w("")
w("########## B. case1/2 判定函数 (sub_1D2FF60 用) ##########")
w("")
decompile("sub_1D2DFE0 (case1 判定)", 0x1D2DFE0)
w("")
decompile("sub_1D2E080 (case2 判定)", 0x1D2E080)
w("")
decompile("sub_1D2CF90 (flag getter)", 0x1D2CF90)
w("")
decompile("sub_1D33370 (sub_1C8D910 用, v344 分支)", 0x1D33370)

# ============ C. v344 汇编定位 ============
w("")
w("########## C. sub_1C8D910 调用 sub_1E2D840 处 (0x1C8DD9D) 汇编 ##########")
for ea in range(0x1C8DD60, 0x1C8DDB0):
    d = idc.GetDisasm(ea)
    w(f"  0x{ea:08X}: {d}")
w("")
w("--- sub_1C8D910 内 mov v344 (edi/esi 赋值) 搜索: 引用 0x1C8DD9D 之前 30 条指令 ---")
start = 0x1C8D800
for ea in range(start, 0x1C8DD9D):
    d = idc.GetDisasm(ea)
    if "mov" in d and ("esi" in d or "edi" in d) and ("push" not in d):
        pass
# 直接找 call sub_1E2D840 前的 6 条 push
w("--- 0x1C8DD9D 前 10 条指令 ---")
for ea in range(0x1C8DD70, 0x1C8DD9E):
    w(f"  0x{ea:08X}: {idc.GetDisasm(ea)}")

# ============ D. sub_1D17690 的 case5 上下文 + 帧 tick 调用者 ============
w("")
w("########## D. sub_1D17690 / sub_1D2FF60 调用者 ##########")
w("")
for addr, name in [(0x1D17690, "sub_1D17690"), (0x1D2FF60, "sub_1D2FF60"),
                   (0x1D30270, "sub_1D30270"), (0x1D3CEF0, "sub_1D3CEF0"),
                   (0x1D3D000, "sub_1D3D000"), (0x1D2DFE0, "sub_1D2DFE0")]:
    w(f"--- xrefs of {name} (0x{addr:X}) ---")
    for xr in idautils.XrefsTo(addr):
        w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
    w("")

log.close()
print("DONE")
