# -*- coding: utf-8 -*-
"""评分特殊判定: 破招/极限闪避/暴击 在评分对象的位置"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_rank_special.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 评分特殊判定分析 ===")
w("")

# 1. sub_1E2B930 完整反编译
w("===== sub_1E2B930 完整 =====")
try:
    cf = ida_hexrays.decompile(0x1E2B930)
    txt = str(cf)
    lines = txt.splitlines()
    for l in lines[96:]:
        w(l)
except Exception as e:
    w(f"ERR {e}")
w("")

# 2. 0x524 周边字段 (评分对象 this+0x500..0x560)
w("===== 评分对象 this+0x500..0x560 引用 (0x524 周边) =====")
# 搜索含 [reg+524h] 的函数
for ea in range(0x401000, 0x5294000):
    pass  # 太慢, 用 xrefs 方式

# 3. 搜索引用 sub_1DD2100 的调用者
w("===== sub_1DD2100 调用者 =====")
for xr in idautils.XrefsTo(0x1DD2100):
    fn = idaapi.get_func(xr.frm)
    fname = idc.get_func_name(xr.frm) if fn else "?"
    w(f"  0x{xr.frm:08X} func={fname}")

# 4. 搜索含 [reg+524h] 的所有指令 (评分等级读取点)
w("")
w("===== [reg+524h] 读取点 (评分等级使用者) =====")
import re
found = {}
for seg in idautils.Segments():
    for ea in idautils.FuncItems(seg):
        d = idc.GetDisasm(ea)
        if re.search(r'\[(eax|ecx|edx|esi|edi|ebx|ebp)\+524h\]', d):
            fn = idc.get_func_name(ea)
            found.setdefault(ea, d)
for ea, d in found.items():
    fn = idc.get_func_name(ea)
    w(f"  0x{ea:08X}: {d}  func={fn}")
w(f"total: {len(found)}")

log.close()
print("DONE")
