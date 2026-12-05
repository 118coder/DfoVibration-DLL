# -*- coding: utf-8 -*-
"""第四轮: sub_1E2D840 调用者 case 语义映射 + sub_1DACC40 帧tick + sub_276D580"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_final_cfc0d.txt"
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

w("########## sub_1E2D840 调用者 (评分事件 case 语义) ##########")
w("")
for fn, addr in [("sub_137BB80", 0x137BB80),      # 任务判定域
                 ("sub_1BFD5B0", 0x1BFD5B0),      # 战斗域
                 ("sub_1C58AC0", 0x1C58AC0),
                 ("sub_1C5BEE0", 0x1C5BEE0),
                 ("sub_1C617E0", 0x1C617E0),
                 ("sub_1C8D910", 0x1C8D910),
                 ("sub_1D17690", 0x1D17690),
                 ("sub_1D2FF60", 0x1D2FF60),
                 ("sub_1D30270", 0x1D30270),
                 ("sub_1D3CEF0", 0x1D3CEF0),
                 ("sub_1D3D000", 0x1D3D000)]:
    decompile(fn, addr)
    w("")

w("")
w("########## 帧 tick / 分发 ##########")
w("")
decompile("sub_1DACC40 (帧tick: 事件7+14)", 0x1DACC40)
w("")
decompile("sub_276D580 (sub_1DD93B0 调用者, 0-17事件分发)", 0x276D580)
w("")
decompile("sub_1E2BCB0 (UI评价文字触发器)", 0x1E2BCB0)
w("")
decompile("sub_1DD2310 (case1/2 取值)", 0x1DD2310)
w("")
decompile("sub_1DD2480 (case9 前置)", 0x1DD2480)
w("")
decompile("sub_1DD2440 (case10 前置)", 0x1DD2440)
w("")
decompile("sub_1DD2560 (case8 前置)", 0x1DD2560)

log.close()
print("DONE")
