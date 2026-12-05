# -*- coding: utf-8 -*-
"""补充：onShakeInput处理器 + 玩家对象获取链 + dword_415C5D8结构"""
import ida_auto, ida_funcs, ida_hexrays, idautils, ida_bytes, idc, ida_segment

LOG = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_report6.txt"

def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")

ida_auto.auto_wait()

log("=== REPORT 6 ===")

# 1. sub_2AFADB0 (onShakeInput 处理) 反编译
log("\n[1] sub_2AFADB0 decompile")
try:
    f = ida_funcs.get_func(0x02AFADB0)
    log("func range 0x%X-0x%X" % (f.start_ea, f.end_ea))
    cf = ida_hexrays.decompile(0x02AFADB0)
    log(str(cf))
except Exception as e:
    log("FAIL %r" % e)

# 2. sub_2AFADB0 的 callers
log("\n[2] callers of sub_2AFADB0")
for x in idautils.XrefsTo(0x02AFADB0, 0):
    log("  0x%08X %s" % (x.frm, ida_funcs.get_func_name(x.frm)))

# 3. 0x03CB2534 区（on* 名字表）引用者
log("\n[3] refs of on* name table region")
for ea in [0x03CB25C8, 0x03CB2534, 0x03CB2550, 0x03CB25D8]:
    for x in idautils.XrefsTo(ea, 0):
        log("  str 0x%08X <- 0x%08X (%s)" % (ea, x.frm, ida_funcs.get_func_name(x.frm)))

# 4. AIBridge 管理器：sub_CBF580 + dword_415C5D8 引用
log("\n[4] sub_CBF580 decompile")
try:
    cf = ida_hexrays.decompile(0x00CBF580)
    log(str(cf))
except Exception as e:
    log("FAIL %r" % e)

log("\n[5] refs to dword_415C5D8")
for x in idautils.XrefsTo(0x0415C5D8, 0):
    log("  0x%08X %s" % (x.frm, ida_funcs.get_func_name(x.frm)))

# 6. 对象获取：sub_1DA9BD0 (a2->object)
log("\n[6] sub_1DA9BD0 decompile (head)")
try:
    f = ida_funcs.get_func(0x01DA9BD0)
    log("range 0x%X-0x%X" % (f.start_ea, f.end_ea))
    cf = ida_hexrays.decompile(0x01DA9BD0)
    log(str(cf)[:4000])
except Exception as e:
    log("FAIL %r" % e)

log("\n[7] sub_149FD90 decompile (head)")
try:
    f = ida_funcs.get_func(0x0149FD90)
    log("range 0x%X-0x%X" % (f.start_ea, f.end_ea))
    cf = ida_hexrays.decompile(0x0149FD90)
    log(str(cf)[:2500])
except Exception as e:
    log("FAIL %r" % e)

log("\n=== DONE 6 ===")
idc.save_database("", 0)
