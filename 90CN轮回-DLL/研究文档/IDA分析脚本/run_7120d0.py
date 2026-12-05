# -*- coding: utf-8 -*-
"""验证库 + 镜头震动: sub_7120D0 调用者 + 同类处理器调用者数"""
import idaapi, idautils, idc, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_7120d0.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("===== 库打开成功 =====")

w("")
w("##### 1. sub_7120D0 调用者 #####")
n = 0
for x in idautils.XrefsTo(0x7120D0, 0):
    fn = ida_funcs.get_func_name(x.frm)
    w(f"  @ 0x{x.frm:X} in {fn}: {idc.GetDisasm(x.frm)}")
    n += 1
    if n > 40:
        w("  ..."); break
w(f"  total={n}")

w("")
w("##### 2. 同类动画事件处理器调用者数 #####")
for fn, addr in [("sub_712E80", 0x712E80), ("sub_715C30", 0x715C30), ("sub_87AE90", 0x87AE90), ("sub_214C350", 0x214C350), ("sub_231BB80", 0x231BB80)]:
    n = 0
    for x in idautils.XrefsTo(addr, 0):
        n += 1
    w(f"  {fn} (0x{addr:X}): {n} 调用者")

log.close()
print("DONE")
