# -*- coding: utf-8 -*-
"""深挖 a6 完整标志位: E010E0 存储 + 大函数调用者的标志计算"""
import ida_auto, ida_funcs, ida_hexrays, idautils, idc, ida_bytes

LOG = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_a6.txt"

def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")

ida_auto.auto_wait()
log("=== A6 DEEP DIVE ===")

# 1. E010E0 中 a6 的使用(存到对象哪个字段)
log("\n[1] sub_E010E0 a6 usage")
try:
    cf = ida_hexrays.decompile(0x00E010E0)
    txt = str(cf)
    # 找 a6 相关行
    for line in txt.splitlines():
        if "a6" in line and ("=" in line or ")" in line):
            log("  %s" % line.strip()[:150])
except Exception as e:
    log("FAIL %r" % e)

# 2. 大函数调用 E03210 前的完整标志计算
log("\n[2] big callers flag computation (around E03210 call)")
for fn in [0x01D8A140, 0x0276D580, 0x017C8010, 0x01BF4860]:
    f = ida_funcs.get_func(fn)
    if not f: continue
    log("\n--- 0x%08X %s size=%d ---" % (fn, ida_funcs.get_func_name(fn), f.end_ea - f.start_ea))
    try:
        cf = ida_hexrays.decompile(fn)
        txt = str(cf)
        # 找 E03210 调用前 40 行
        idx = 0
        cnt = 0
        while cnt < 4:
            idx = txt.find("sub_E03210", idx)
            if idx < 0: break
            log("...call ctx:")
            log(txt[max(0, idx-1600):idx+200])
            idx += 10
            cnt += 1
    except Exception as e:
        log("FAIL %r" % e)

log("\n=== DONE ===")
idc.save_database("", 0)
