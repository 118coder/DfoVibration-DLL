# -*- coding: utf-8 -*-
"""第九阶段: +0x110 写者函数完整反编译 + 评分对象确认"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_score_130i.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 第九阶段: +0x110 写者 ===")
w("")

# 写者: mov [esi+110h], reg
writers = {
    0x15C3EB0: "mov [esi+110h], eax (写者)",
    0x2BD4720: "mov [esi+110h], edx (写者)",
    0x1A3B880: "mov byte ptr [esi+110h], 0/1 (布尔标志)",
    0x844270:  "mov byte ptr [esi+110h], 0 (清除标志)",
}
for ea, tag in writers.items():
    w(f"===== {idc.get_func_name(ea)} @ 0x{ea:X} [{tag}] =====")
    try:
        cf = ida_hexrays.decompile(ea)
        w(str(cf))
    except Exception as e:
        w(f"ERR {e}")
    w("")

# 读者: mov ecx, [esi+110h] 后调用 vtable (评分对象指针 -> 调用方法)
for ea in [0x27E2090, 0x2BCD4E0]:
    w(f"===== {idc.get_func_name(ea)} @ 0x{ea:X} [读者] =====")
    try:
        cf = ida_hexrays.decompile(ea)
        txt = str(cf)
        lines = txt.splitlines()
        for i, l in enumerate(lines):
            if "110" in l:
                for j in range(max(0, i-5), min(len(lines), i+8)):
                    w(f"    {lines[j]}")
                w("    ---")
    except Exception as e:
        w(f"ERR {e}")
    w("")

log.close()
print("DONE ->", OUT)
