# -*- coding: utf-8 -*-
"""Callers + 字符串扫描(ASCII/UTF16)"""
import ida_auto, ida_funcs, ida_hexrays, ida_bytes, idautils, idc

LOG = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_report4.txt"

def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")

ida_auto.auto_wait()

TARGETS = {
    0x00788440: "behavior_lua_vcall_Proc",
    0x00788460: "behavior_lua_vcall_OnUseSkill",
    0x00788480: "behavior_lua_vcall_OnDamage",
    0x007885A0: "behavior_lua_vcall_OnAttack",
    0x00788700: "behavior_lua_vcall_OnResetComboDamage",
    0x00788730: "behavior_lua_vcall_OnStartBattle",
    0x00788750: "behavior_lua_vcall_ProcDamage_Down",
    0x00788760: "behavior_lua_vcall_OnActionEnd_or_OnActionSkillEnd",
    0x007884C0: "behavior_lua_vcall_OnTargetDie",
    0x00CBD830: "AIBridge_getObjectInfo_projection",
    0x00E00F30: "damage_font_manager_construct_and_register_protocol",
}

log("=== REPORT 4: CALLERS + DECOMP ===")
for ea, name in TARGETS.items():
    log("\n[callers of 0x%08X %s]" % (ea, name))
    seen = set()
    cnt = 0
    for x in idautils.XrefsTo(ea, 0):
        f = ida_funcs.get_func(x.frm)
        fname = ida_funcs.get_func_name(x.frm) if f else hex(x.frm)
        if x.frm in seen:
            continue
        seen.add(x.frm)
        log("  0x%08X %s" % (x.frm, fname))
        cnt += 1
        if cnt >= 30:
            log("  ...(cut)")
            break

log("\n=== DECOMP OF FIRST CALLERS ===")
for ea, name in TARGETS.items():
    n = 0
    for x in idautils.XrefsTo(ea, 0):
        f = ida_funcs.get_func(x.frm)
        if not f:
            continue
        if n >= 2:
            break
        n += 1
        fname = ida_funcs.get_func_name(x.frm)
        log("\n----- caller 0x%08X %s (of %s) -----" % (x.frm, fname, name))
        try:
            cf = ida_hexrays.decompile(x.frm)
            log(str(cf)[:6000])
        except Exception as e:
            log("decompile FAILED: %r" % e)

# ---------- 字符串扫描 ----------
log("\n\n=== ASCII STRING SCAN ===")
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
            if len(cur) >= 4:
                out.append((start, bytes(cur)))
            cur = bytearray()
        ea += 1
    return out

def scan_utf16(a, b):
    out = []
    cur = bytearray(); start = 0
    ea = a
    while ea < b:
        v = ida_bytes.get_byte(ea)
        v2 = ida_bytes.get_byte(ea + 1) if ea + 1 < b else 0
        if 0x20 <= v < 0x7F and v2 == 0:
            if not cur: start = ea
            cur.append(v)
            ea += 2
        else:
            if len(cur) >= 3:
                out.append((start, bytes(cur)))
            cur = bytearray()
            ea += 1
    return out

KW = [b"us_extend", b"extend", b"Loaded", b"vibrat", b"Vibrat", b"shake", b"Shake",
      b"camera", b"Camera", b"cam_", b"hit", b"Hit", b"damage", b"Damage",
      b"combo", b"Combo", b"attack", b"Attack", b"skill", b"Skill", b"xinput",
      b"XInput", b"directinput", b"DirectInput", b"joy", b"Joy", b"rumble",
      b"Rumble", b"gamepad", b"dungeon", b"Dungeon", b"monster", b"effect",
      b"Effect", b"zoom", b"Zoom", b"screen", b"Screen", b"dll", b".ini",
      b"behavior", b"lua", b"Lua", b"AI", b"cam", b"Cam", b"pad", b"Pad"]

hits = {}
for seg_start, seg_end in [(0x00401000, 0x05294000), (0x05374000, 0x053A9000),
                           (0x053AA000, 0x055C6000), (0x055C6000, 0x0571B000)]:
    for s_ea, sv in scan_ascii(seg_start, seg_end):
        low = sv.lower()
        for k in KW:
            if k.lower() in low:
                hits.setdefault(k, []).append((s_ea, sv))
                break
    for s_ea, sv in scan_utf16(seg_start, seg_end):
        low = sv.lower()
        for k in KW:
            if k.lower() in low:
                hits.setdefault(k, []).append((s_ea, sv))
                break

log("ASCII/UTF16 keyword hits:")
for k in KW:
    lst = hits.get(k)
    if lst:
        log("\n[%s] %d" % (k.decode("ascii", "replace"), len(lst)))
        for ea, sv in lst[:50]:
            log("  0x%08X %r" % (ea, sv[:100]))
        if len(lst) > 50:
            log("  ... total %d" % len(lst))

log("\n=== DONE 4 ===")
idc.save_database("", 0)
