# -*- coding: utf-8 -*-
"""伤害类型字段 0xEF0/0xEF6/0xEF7 十六进制写入搜索"""
import idaapi, idautils, idc, re

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_crit8.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 伤害类型字段 hex 写入 ===")
w("")

# 搜索 [reg+0EF0h] [reg+0EF6h] [reg+0EF7h] 任意访问 (读写)
for off_hex in ['0EF0h', '0EF6h', '0EF7h']:
    w(f"===== +{off_hex} 访问 =====")
    cnt = 0
    for seg in idautils.Segments():
        for ea in idautils.FuncItems(seg):
            d = idc.GetDisasm(ea)
            if f'+{off_hex}' in d:
                fn = idc.get_func_name(ea)
                w(f"  0x{ea:08X}: {d}  func={fn}")
                cnt += 1
                if cnt > 15:
                    w("  ...")
                    break
        if cnt > 15:
            break
    w(f"total: {cnt}")
    w("")

log.close()
print("DONE")
