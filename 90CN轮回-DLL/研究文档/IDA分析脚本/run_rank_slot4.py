# -*- coding: utf-8 -*-
"""n2500 vtable[757] (场景槽号来源) + 评分对象字段布局"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_rank_slot4.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 场景槽号来源分析 ===")
w("")

# 1. n2500 vtable 3028 槽的函数指针
# 从 n2500 引用者中找 vtable+3028 的调用, 或直接查 n2500 的 vtable 构造
# 方法: 搜索所有含 +3028 偏移的调用
w("===== 调用 n2500 vtable+3028 的位置 =====")
cnt = 0
for ea in range(0x401000, 0x5294000, 4):
    d = idc.GetDisasm(ea)
    if '+ 3028)' in d or '+3028)' in d:
        fn = idc.get_func_name(ea)
        w(f"  0x{ea:08X}: {d}  func={fn}")
        cnt += 1
        if cnt > 15:
            w("  ...")
            break
w(f"total shown: {cnt}")

# 2. 评分对象 dword_4187B54 的写入点 (谁设置它)
w("")
w("===== dword_4187B54 写入点 =====")
for xr in idautils.XrefsTo(0x4187B54):
    d = idc.GetDisasm(xr.frm)
    if 'mov' in d.lower() and 'dword_4187B54' in d and 'ecx' not in d:
        fn = idc.get_func_name(xr.frm)
        w(f"  0x{xr.frm:08X}: {d}  func={fn}")
        break

# 3. 评分对象分配/初始化
w("")
w("===== 引用 dword_4187B54 的函数 (对象操作者) =====")
fns = set()
for xr in idautils.XrefsTo(0x4187B54):
    fn = idc.get_func_name(xr.frm)
    fns.add(fn)
for f in sorted(fns):
    w(f"  {f}")

log.close()
print("DONE")
