# -*- coding: utf-8 -*-
"""伤害类型字段写入者: +3828/+3830/+3831"""
import idaapi, idautils, idc, ida_hexrays, re

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_crit7.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 伤害类型字段写入者 ===")
w("")

# 搜索 [reg+3828/3830/3831] 写入
for off in [3828, 3830, 3831]:
    w(f"===== [reg+{off}] 写入点 =====")
    cnt = 0
    for seg in idautils.Segments():
        for ea in idautils.FuncItems(seg):
            d = idc.GetDisasm(ea)
            if f'+{off}]' in d and ('mov' in d.lower() or 'lea' in d.lower()):
                fn = idc.get_func_name(ea)
                w(f"  0x{ea:08X}: {d}  func={fn}")
                cnt += 1
                if cnt > 12:
                    w("  ...")
                    break
        if cnt > 12:
            break
    w(f"total: {cnt}")
    w("")

log.close()
print("DONE")
