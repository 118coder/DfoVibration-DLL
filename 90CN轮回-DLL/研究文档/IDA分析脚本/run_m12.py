# -*- coding: utf-8 -*-
"""深挖 manager+12 写入者: dword_415D2B4 引用函数中的 +12 写入"""
import ida_auto, ida_funcs, ida_hexrays, idautils, idc

LOG = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_m12.txt"

def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")

ida_auto.auto_wait()
log("=== MANAGER+12 DIVE ===")

# dword_415D2B4 引用者中, 反编译并查找 + 12 偏移的写操作
REFS = [0x00E01060, 0x00E010E0, 0x00E03210, 0x00DFFDB0, 0x00DFE480,
        0x00DFD280, 0x00DFF560, 0x00DFF460, 0x00DFCDD0, 0x00E00F30,
        0x00E03210, 0x00DFDC40]

for ea in REFS:
    fn = ida_funcs.get_func(ea)
    if not fn:
        continue
    try:
        cf = ida_hexrays.decompile(ea)
        txt = str(cf)
        hits = []
        for line in txt.splitlines():
            s = line.strip()
            if ("+ 12" in s or "+12" in s or "[12]" in s or "\[12\]" in s) and ("=" in s):
                hits.append(s[:160])
        if hits:
            log("\n--- 0x%08X %s ---" % (ea, ida_funcs.get_func_name(ea)))
            for h in hits[:20]:
                log("  %s" % h)
    except Exception:
        pass

# 检查 E010E0 完整反编译里 manager 相关(用 dword_415D2B4 的用法)
log("\n[E010E0 dword_415D2B4 usage]")
try:
    cf = ida_hexrays.decompile(0x00E010E0)
    txt = str(cf)
    for i, line in enumerate(txt.splitlines()):
        if "415D2B4" in line or "dword_415D2B4" in line:
            log("  %s" % line.strip()[:160])
except Exception as e:
    log("FAIL %r" % e)

log("\n=== DONE ===")
idc.save_database("", 0)
