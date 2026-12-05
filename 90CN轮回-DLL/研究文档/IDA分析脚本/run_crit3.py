# -*- coding: utf-8 -*-
"""评分触发链: sub_1593CC0/D40/DC0 调用者 + 355状态写入方"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_crit3.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 评分触发链 ===")
w("")

# sub_1593CC0 / D40 / DC0 调用者
for ea in [0x1593CC0, 0x1593D40, 0x1593DC0]:
    w(f"===== sub_{ea:X} 调用者 =====")
    for xr in idautils.XrefsTo(ea):
        fn = idc.get_func_name(xr.frm)
        w(f"  0x{xr.frm:08X} func={fn} : {idc.GetDisasm(xr.frm)}")
    w("")

# 355 状态写入: 搜索含 +355 的写入
w("===== [reg+355] 状态写入 (sub_1E869F0+355) =====")
import re
cnt = 0
for seg in idautils.Segments():
    for ea in idautils.FuncItems(seg):
        d = idc.GetDisasm(ea)
        if re.search(r'mov\s+byte ptr \[[^\]]+\+355\],', d):
            fn = idc.get_func_name(ea)
            w(f"  0x{ea:08X}: {d}  func={fn}")
            cnt += 1
            if cnt > 15:
                w("  ...")
                break
    if cnt > 15:
        break
w(f"total: {cnt}")

log.close()
print("DONE")
