# -*- coding: utf-8 -*-
"""v348(渲染类型)在 E010E0 中的存储位置"""
import ida_auto, ida_funcs, ida_hexrays, idautils, idc

LOG = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_v348.txt"

def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")

ida_auto.auto_wait()
log("=== V348 STORAGE ===")

try:
    cf = ida_hexrays.decompile(0x00E010E0)
    txt = str(cf)
    lines = txt.splitlines()
    for i, line in enumerate(lines):
        if "v348" in line:
            log("  %s" % line.strip()[:180])
except Exception as e:
    log("FAIL %r" % e)

log("\n=== DONE ===")
idc.save_database("", 0)
