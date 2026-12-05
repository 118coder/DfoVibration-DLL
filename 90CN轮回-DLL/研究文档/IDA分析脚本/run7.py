# -*- coding: utf-8 -*-
"""最终：段权限 + AIBridge单例链 + 玩家对象查找 + 对象属性读取器"""
import ida_auto, ida_funcs, ida_hexrays, idautils, ida_bytes, idc, ida_segment

LOG = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_report7.txt"

def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")

ida_auto.auto_wait()
log("=== REPORT 7 ===")

def seg_perm(ea):
    s = ida_segment.getseg(ea)
    if not s:
        return None
    p = s.perm
    return "perm=%s name=%s" % (hex(p), idc.get_segm_name(s.start_ea))

log("[1] segment perms")
for ea in [0x036BE400, 0x03CB2634, 0x007885A0, 0x02AFADB0, 0x0415C5D8, 0x0415D2B4, 0x00401000]:
    log("  0x%08X %s" % (ea, seg_perm(ea)))

log("\n[2] sub_CBF510 / sub_CBF290 / sub_CBF580")
for ea in [0x00CBF510, 0x00CBF290, 0x00CBF580]:
    try:
        cf = ida_hexrays.decompile(ea)
        log("--- 0x%08X ---" % ea)
        log(str(cf))
    except Exception as e:
        log("FAIL 0x%08X %r" % (ea, e))

log("\n[3] dword_415C5EC / dword_415C5D8 refs detail")
for g in [0x0415C5EC, 0x0415C5D8, 0x0415D2B4]:
    log("-- global 0x%08X" % g)
    for x in idautils.XrefsTo(g, 0):
        log("  0x%08X %s" % (x.frm, ida_funcs.get_func_name(x.frm)))

log("\n[4] sub_1C2B520 head")
try:
    f = ida_funcs.get_func(0x01C2B520)
    log("range 0x%X-0x%X" % (f.start_ea, f.end_ea))
    cf = ida_hexrays.decompile(0x01C2B520)
    log(str(cf)[:3000])
except Exception as e:
    log("FAIL %r" % e)

log("\n[5] sub_2C57120 (AIBridge impl) decompile head")
try:
    f = ida_funcs.get_func(0x02C57120)
    log("range 0x%X-0x%X" % (f.start_ea, f.end_ea))
    cf = ida_hexrays.decompile(0x02C57120)
    log(str(cf)[:3500])
except Exception as e:
    log("FAIL %r" % e)

log("\n[6] sub_2767D50 (object registry lookup) head")
try:
    f = ida_funcs.get_func(0x02767D50)
    log("range 0x%X-0x%X" % (f.start_ea, f.end_ea))
    cf = ida_hexrays.decompile(0x02767D50)
    log(str(cf)[:3500])
except Exception as e:
    log("FAIL %r" % e)

log("\n=== DONE 7 ===")
idc.save_database("", 0)
