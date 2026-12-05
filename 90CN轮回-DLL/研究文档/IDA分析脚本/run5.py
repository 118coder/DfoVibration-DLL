# -*- coding: utf-8 -*-
"""提取行为API表 / 事件表 / onShakeInput 引用链"""
import ida_auto, ida_funcs, ida_hexrays, ida_bytes, idautils, idc

LOG = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_report5.txt"

def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")

ida_auto.auto_wait()

def scan_ascii(a, b):
    out = []
    cur = bytearray(); start = 0
    ea = a
    while ea < b:
        v = ida_bytes.get_byte(ea)
        if 0x20 <= v < 0x7F:
            if not cur: start = ea
            cur.append(v)
        else:
            if len(cur) >= 3:
                out.append((start, bytes(cur)))
            cur = bytearray()
        ea += 1
    return out

log("=== REPORT 5 ===")

# 1. 行为事件名字符串表 (0x036BE000-0x036BE700)
log("\n[1] BEHAVIOR EVENT NAMES 0x036BE000-0x036BE700")
for ea, sv in scan_ascii(0x036BE000, 0x036BE700):
    log("  0x%08X %r" % (ea, sv))

# 2. 行为API查询表 (0x0377B000-0x0377C200)
log("\n[2] BEHAVIOR QUERY API NAMES 0x0377B000-0x0377C200")
for ea, sv in scan_ascii(0x0377B000, 0x0377C200):
    log("  0x%08X %r" % (ea, sv))

# 3. onShakeInput 引用
log("\n[3] onShakeInput xrefs")
for ea, sv in scan_ascii(0x03CB2400, 0x03CB2800):
    log("  0x%08X %r" % (ea, sv))
for ea, sv in scan_ascii(0x03CB2400, 0x03CB2800):
    if b"Shake" in sv or b"shak" in sv.lower():
        for x in idautils.XrefsTo(ea, 0):
            log("  xref to 0x%08X from 0x%08X (%s)" % (ea, x.frm, ida_funcs.get_func_name(x.frm)))

# 4. 行为API注册表分析: 找 getDamageValue 的 xref
log("\n[4] getDamageValue xrefs")
for ea, sv in scan_ascii(0x0377B000, 0x0377C200):
    if b"getDamageValue" in sv or b"ComboHpRate" in sv or b"AttackArea" in sv or b"isEnableAttackAction" in sv:
        for x in idautils.XrefsTo(ea, 0):
            log("  str 0x%08X %r -> 0x%08X (%s)" % (ea, sv, x.frm, ida_funcs.get_func_name(x.frm)))

# 5. 0x036BE4xx 事件分发表内容（behavior_lua_vcall_* 的调用来源）
log("\n[5] event dispatch table 0x036BE000-0x036BE500 raw dwords")
ea = 0x036BE000
while ea < 0x036BE500:
    d = ida_bytes.get_dword(ea)
    log("  0x%08X: 0x%08X" % (ea, d))
    ea += 4

log("\n=== DONE 5 ===")
idc.save_database("", 0)
