# -*- coding: utf-8 -*-
"""背击/破招判定: sub_1C58AC0 完整反编译 (找朝向比较/受击状态)"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_1c58ac0_full.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

try:
    f = ida_funcs.get_func(0x1C58AC0)
    if f:
        cf = ida_hexrays.decompile(f)
        s = str(cf) if cf else "  failed"
        lines = s.split("\n")
        w(f"  (total {len(lines)} lines)")
        # 输出函数体 (跳过变量声明部分, 从第一个 if/return 开始)
        start = 0
        for i, l in enumerate(lines):
            if l.strip().startswith("if") or l.strip().startswith("return") or l.strip().startswith("v") and "=" in l and "[" not in l:
                start = i
                break
        for l in lines[start:start+250]:
            w(l)
    else:
        w("  no func")
except Exception as e:
    w(f"  err {e}")

log.close()
print("DONE")
