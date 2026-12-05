# -*- coding: utf-8 -*-
"""sub_DFCC90(a6检查函数) + E010E0 a6分支语义 + v88(暴击?)来源"""
import ida_auto, ida_funcs, ida_hexrays, idautils, idc

LOG = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_a6b.txt"

def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")

ida_auto.auto_wait()
log("=== A6 PART2 ===")

log("\n[1] sub_DFCC90 decompile")
try:
    cf = ida_hexrays.decompile(0x00DFCC90)
    log(str(cf))
except Exception as e:
    log("FAIL %r" % e)

log("\n[2] sub_DFCC90 callers")
for x in idautils.XrefsTo(0x00DFCC90, 0):
    log("  0x%08X %s" % (x.frm, ida_funcs.get_func_name(x.frm)))

log("\n[3] E010E0 a6 full branches")
try:
    cf = ida_hexrays.decompile(0x00E010E0)
    txt = str(cf)
    lines = txt.splitlines()
    for i, line in enumerate(lines):
        if "a6" in line:
            # 输出前后几行
            for j in range(max(0, i-2), min(len(lines), i+4)):
                log("  %s" % lines[j].strip()[:160])
            log("  ---")
except Exception as e:
    log("FAIL %r" % e)

log("\n[4] sub_1BF4860 v88 origin (first assignment)")
try:
    cf = ida_hexrays.decompile(0x01BF4860)
    txt = str(cf)
    lines = txt.splitlines()
    for i, line in enumerate(lines):
        if "v88" in line and ("=" in line) and "v88 =" in line:
            log("  %s" % line.strip()[:180])
            if i > 0: log("  prev: %s" % lines[i-1].strip()[:180])
except Exception as e:
    log("FAIL %r" % e)

log("\n=== DONE ===")
idc.save_database("", 0)
