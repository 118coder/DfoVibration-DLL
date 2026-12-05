# -*- coding: utf-8 -*-
"""搜索朝向/方向/角度相关函数名"""
import idaapi, idautils, idc, ida_funcs, ida_name

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_facenames.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

KEYWORDS = ["face", "dir", "turn", "angle", "orient", "look", "facing", "toward"]

w("##### 函数名含朝向关键词 #####")
count = 0
# 遍历 .text 段的函数
for s in idautils.Segments():
    seg = idaapi.getseg(s)
    if not seg:
        continue
    ea = seg.start_ea
    while ea < seg.end_ea:
        f = ida_funcs.get_func(ea)
        if f:
            nm = ida_funcs.get_func_name(f.start_ea)
            if nm and nm.lower().startswith("sub_") is False:
                for kw in KEYWORDS:
                    if kw in nm.lower():
                        w(f"  0x{f.start_ea:X}: {nm}")
                        count += 1
                        break
            ea = f.end_ea
        else:
            ea += 1
w(f"  total={count}")

log.close()
print("DONE")
