# -*- coding: utf-8 -*-
"""反编译关键战斗函数 + 调用链 + 字符串扫描"""
import ida_auto, ida_hexrays, ida_funcs, ida_xref, ida_bytes, ida_segment, idc

LOG = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_report3.txt"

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
    0x007887F0: "behavior_lua_vcall_OnChangeState_or_OnActionSkillEnd",
    0x007BCE80: "behavior_lua_populate_MyInfo_context",
    0x007BD0E0: "behavior_lua_populate_EnemyInfo_context",
    0x00E00F30: "damage_font_manager_construct_and_register_protocol",
    0x00CBD830: "AIBridge_getObjectInfo_projection",
    0x00CBE0B0: "AIBridge_getObjectInfo",
    0x007884C0: "behavior_lua_vcall_OnTargetDie",
}

log("=== REPORT 3: 反编译 ===")
for ea, name in TARGETS.items():
    f = ida_funcs.get_func(ea)
    if not f:
        log("0x%08X %s: NO FUNC" % (ea, name))
        continue
    log("\n----- 0x%08X %s -----" % (ea, name))
    try:
        cf = ida_hexrays.decompile(ea)
        log(str(cf))
    except Exception as e:
        log("decompile FAILED: %r" % e)
        for line in idc.generate_disasm_line_range(ea, ea + 0x200, 0):
            log("  " + line)

# 调用者 (xrefs)
log("\n\n=== CALLERS (xrefs) ===")
for ea, name in TARGETS.items():
    log("\n[callers of 0x%08X %s]" % (ea, name))
    n = 0
    for x in ida_xref.get_xrefs_to(ea, 0):
        log("  0x%08X from func %s" % (x.frm, ida_funcs.get_func_name(x.frm)))
        n += 1
        if n >= 25:
            log("  ...")
            break

# 字符串扫描（ASCII 可打印, 长度>=4）在 0x00401000-0x05722000 之间
log("\n\n=== STRING SCAN (ascii>=4) ===")
def scan_range(a, b, label):
    out = []
    cur = bytearray()
    start = 0
    ea = a
    while ea < b:
        v = ida_bytes.get_byte(ea)
        if 0x20 <= v < 0x7F:
            if not cur:
                start = ea
            cur.append(v)
        else:
            if len(cur) >= 4:
                out.append((start, bytes(cur)))
            cur = bytearray()
        ea += 1
    return out

KW = [b"us_extend", b"extend_dll", b".ini", b"Loaded", b"vibrat", b"Vibrat",
      b"shake", b"Shake", b"camera", b"Camera", b"cam_", b"hit", b"Hit",
      b"damage", b"Damage", b"combo", b"Combo", b"attack", b"Attack",
      b"skill", b"Skill", b"xinput", b"XInput", b"directinput", b"DirectInput",
      b"joy", b"Joy", b"pad", b"Pad", b"rumble", b"Rumble", b"gamepad",
      b"dungeon", b"monster", b"stage", b"effect", b"Effect", b"motion",
      b"zoom", b"Zoom", b"screen", b"Screen", b"dof_", b"dfovib"]

hits = {}
for s in idautils_strings():
    pass

def idautils_strings():
    for s in idautils.Strings():
        yield s

import idautils
for s in idautils.Strings():
    try:
        sv = bytes(s.data)
    except Exception:
        continue
    low = sv.lower()
    for k in KW:
        if k.lower() in low:
            hits.setdefault(k, []).append((s.ea, sv))
            break

for k in KW:
    lst = hits.get(k)
    if lst:
        log("\n[%s] %d:" % (k.decode("ascii", "replace"), len(lst)))
        for ea, sv in lst[:40]:
            log("  0x%08X %r" % (ea, sv[:100]))
        if len(lst) > 40:
            log("  ... total %d" % len(lst))

log("\n=== DONE 3 ===")
idc.save_database("", 0)
