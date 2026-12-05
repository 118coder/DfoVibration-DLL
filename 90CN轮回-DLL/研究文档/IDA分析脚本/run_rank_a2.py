# -*- coding: utf-8 -*-
"""sub_1E398D0 调用 sub_1E2B930 的 a2 来源 + 评分等级完整链"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_rank_a2.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 评分 a2 来源 + 等级链 ===")
w("")

# 1. sub_1E398D0 调用 sub_1E2B930 处上下文
w("===== 0x1E39B4B 调用上下文 (a2/a3 来源) =====")
fn = idaapi.get_func(0x1E39B4B)
if fn:
    for ea in idautils.FuncItems(fn.start_ea):
        if 0x1E39B00 <= ea <= 0x1E39B60:
            w(f"  0x{ea:08X}: {idc.GetDisasm(ea)}")

# 2. sub_1E398D0 反编译 (a2 传入者)
w("")
w("===== sub_1E398D0 反编译 =====")
try:
    cf = ida_hexrays.decompile(0x1E398D0)
    txt = str(cf)
    for l in txt.splitlines():
        if '1E2B930' in l or 'call' in l.lower() or 'sub_' in l:
            w(f"  {l}")
except Exception as e:
    w(f"ERR {e}")

# 3. sub_1DD2100 完整 (等级计算, 返回 v2)
w("")
w("===== sub_1DD2100 完整 =====")
try:
    cf = ida_hexrays.decompile(0x1DD2100)
    w(str(cf))
except Exception as e:
    w(f"ERR {e}")

# 4. sub_1DD2100 中 this 的 762 偏移含义 (目标伤害)
w("")
w("===== sub_1DD2100 中 [this+762] 写入方 =====")
# 762*4 = 3048 偏移 (dword index 762)
import re
cnt = 0
for seg in idautils.Segments():
    for ea in idautils.FuncItems(seg):
        d = idc.GetDisasm(ea)
        if '+ 0xBE8]' in d or '+0xBE8]' in d:  # 762*4=3048=0xBE8
            fn = idc.get_func_name(ea)
            w(f"  0x{ea:08X}: {d}  func={fn}")
            cnt += 1
            if cnt > 10:
                break
    if cnt > 10:
        break
w(f"total: {cnt}")

log.close()
print("DONE")
