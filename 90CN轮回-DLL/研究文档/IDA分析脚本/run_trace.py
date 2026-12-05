# -*- coding: utf-8 -*-
"""溯源: E010E0 调用链 + TextOutW 调用点"""
import ida_auto, ida_bytes, ida_funcs, ida_hexrays, idautils, idc

LOG = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_trace.txt"

def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")

ida_auto.auto_wait()
log("=== TRACE ===")

def dump_func(ea, label, maxlen=2500):
    fn = ida_funcs.get_func(ea)
    if not fn:
        log("%s 0x%08X: no func" % (label, ea))
        return
    log("\n--- %s 0x%08X (%s) size=%d ---" % (label, ea, ida_funcs.get_func_name(ea), fn.end_ea - fn.start_ea))
    try:
        cf = ida_hexrays.decompile(ea)
        log(str(cf)[:maxlen])
    except Exception as e:
        log("decompile FAIL: %r" % e)

# 1. E010E0 callers (首次只列)
log("\n[1] E010E0 callers:")
for x in idautils.XrefsTo(0x00E010E0, 0):
    log("  0x%08X %s" % (x.frm, ida_funcs.get_func_name(x.frm)))

# 2. E03210 callers (上层)
log("\n[2] E03210 callers:")
for x in idautils.XrefsTo(0x00E03210, 0):
    log("  0x%08X %s" % (x.frm, ida_funcs.get_func_name(x.frm)))

# 3. E01030 (vtable[0]) callers
log("\n[3] E01030 callers:")
for x in idautils.XrefsTo(0x00E01030, 0):
    log("  0x%08X %s" % (x.frm, ida_funcs.get_func_name(x.frm)))

# 4. TextOutW IAT 0x0571C474 的调用点: FF 15 74 C4 71 05
log("\n[4] TextOutW IAT call sites (FF 15 74C47105):")
pat = bytes([0xFF, 0x15, 0x74, 0xC4, 0x71, 0x05])
ea = 0x00401000
end = 0x05294000
found = []
while ea < end - 6:
    if ida_bytes.get_byte(ea) == 0xFF:
        ok = True
        for k in range(1, 6):
            if ida_bytes.get_byte(ea + k) != pat[k]:
                ok = False
                break
        if ok:
            found.append(ea)
            ea += 6
            continue
    ea += 1
log("call sites: %d" % len(found))
for cs in found[:30]:
    log("  0x%08X func=%s" % (cs, ida_funcs.get_func_name(cs)))

# 5. 反编译前几个 TextOutW 调用点所在函数(找评分相关)
for cs in found[:12]:
    fn = ida_funcs.get_func(cs)
    if fn:
        dump_func(fn.start_ea, "TextOutW caller", 1200)

log("\n=== DONE ===")
idc.save_database("", 0)
