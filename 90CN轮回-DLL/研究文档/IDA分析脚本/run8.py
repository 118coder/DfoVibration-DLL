# -*- coding: utf-8 -*-
"""伤害飘字容器操作分析：找外部可观测的计数"""
import ida_auto, ida_funcs, ida_hexrays, idautils, ida_bytes, idc, ida_ua, ida_segment

LOG = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_report8.txt"

def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")

ida_auto.auto_wait()
log("=== REPORT 8 ===")

# sub_E010E0 完整反编译保存
log("[1] sub_E010E0 full decompile")
try:
    cf = ida_hexrays.decompile(0x00E010E0)
    log(str(cf))
except Exception as e:
    log("FAIL %r" % e)

# 找所有引用 dword_415D2B4 的指令上下文（看取的是哪个偏移）
log("\n[2] dword_415D2B4 usage sites")
for x in idautils.XrefsTo(0x0415D2B4, 0):
    ea = x.frm
    fn = ida_funcs.get_func(ea)
    if not fn:
        continue
    fstart = fn.start_ea
    # 反编译每个使用者，只看含 415D2B4 的函数（小函数才看）
    if fn.end_ea - fstart < 0x2000:
        try:
            cf = ida_hexrays.decompile(fstart)
            txt = str(cf)
            if "415D2B4" in txt or "dword_415D2B4" in txt:
                log("\n--- func 0x%08X (%d bytes) ---" % (fstart, fn.end_ea - fstart))
                log(txt[:5000])
        except Exception as e:
            log("decompile fail 0x%08X: %r" % (fstart, e))

log("\n=== DONE 8 ===")
idc.save_database("", 0)
