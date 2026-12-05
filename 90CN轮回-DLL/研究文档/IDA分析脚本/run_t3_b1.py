# -*- coding: utf-8 -*-
"""任务3-批次1: 镜头震动 - sub_1E268F0 调用者 + 相机对象 dword_4158A38 + SKL 解析"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_t3_b1.txt"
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

w("########## A. sub_1E268F0 (镜头震动入口) 调用者 ##########")
w("")
cnt = 0
for xr in idautils.XrefsTo(0x1E268F0):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
    cnt += 1
    if cnt >= 40:
        break

w("")
w("########## B. dword_4158A38 (相机对象?) xrefs ##########")
w("")
for xr in idautils.XrefsTo(0x4158A38):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

w("")
w("########## C. sub_1E26800 (相机帧更新) 调用者 ##########")
w("")
for xr in idautils.XrefsTo(0x1E26800):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

w("")
w("########## D. 技能区调用者示例: sub_214C350 + sub_231BB80 ##########")
w("")
decompile("sub_214C350", 0x214C350)
w("")
decompile("sub_231BB80", 0x231BB80)

log.close()
print("DONE")
