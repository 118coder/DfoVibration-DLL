# -*- coding: utf-8 -*-
"""IDA 批处理扫描：导入表 + 关键词字符串 + 命名函数统计"""
import ida_auto, ida_nalt, idautils, idc, ida_funcs, ida_name, ida_segment

LOG = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_report.txt"

def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")

ida_auto.auto_wait()

log("=== DFO.exe 批量分析报告 ===")
log("ImageBase: 0x%X" % ida_nalt.get_imagebase())

# 1. 导入表
log("\n[1] IMPORT TABLE")
nmods = ida_nalt.get_import_module_qty()
log("Modules: %d" % nmods)
for i in range(nmods):
    mname = ida_nalt.get_import_module_name(i)
    if not mname:
        continue
    entries = []
    def cb(ea, name, ord_):
        entries.append("%s@0x%08X" % (name, ea))
        return True
    try:
        ida_nalt.enum_import_names(i, cb)
    except Exception as e:
        log("  import enum err mod %d: %r" % (i, e))
    log("  %-24s (%d)" % (mname, len(entries)))
    for e in entries:
        log("    " + e)

# 2. 命名函数统计（官方是否已分析）
log("\n[2] NAMED FUNCTIONS STATS")
n_funcs = 0
n_named = 0
named = []
for f in idautils.Functions():
    n_funcs += 1
    n = ida_funcs.get_func_name(f)
    if n and not n.startswith("sub_") and not n.startswith("."):
        n_named += 1
        named.append((f, n))
log("Total functions: %d, named: %d" % (n_funcs, n_named))
for ea, n in named[:200]:
    log("  0x%08X %s" % (ea, n))

# 3. 关键词字符串
log("\n[3] KEYWORD STRINGS")
keys = [
    b"attack", b"Attack", b"ATK_", b"atk_", b"hit", b"Hit", b"damage", b"Damage",
    b"combo", b"Combo", b"critical", b"Critical", b"crit", b"camera", b"Camera",
    b"shake", b"Shake", b"zoom", b"Zoom", b"vibrat", b"Rumble", b"rumble",
    b"\xb9\xa5\xbb\xf7", b"\xc3\xfc\xd6\xd0", b"\xc9\xcb\xba\xa6", b"\xbe\xb5\xcd\xb7",
    b"\xd5\xf0\xb6\xaf", b"\xc1\xac\xbb\xf7", b"\xb1\xac\xbb\xf7", b"xinput",
    b"XInput", b"XINPUT", b"joypad", b"JoyPad", b"joystick", b"Joystick",
    b"gamepad", b"Gamepad", b"pad_", b"Pad", b"HitEffect", b"hit_effect",
    b"effect", b"Effect", b"EFFECT", b"action", b"Action", b"skill", b"Skill",
    b"dungeon", b"Dungeon", b"monster", b"Monster", b"npc", b"NPC",
    b"player", b"Player", b"character", b"Character", b"move", b"Move",
]
import collections
found = collections.defaultdict(list)
try:
    for s in idautils.Strings():
        try:
            sv = s.data  # bytes
        except Exception:
            sv = b""
        for k in keys:
            if k in sv:
                found[k].append((s.ea, sv))
                break
except Exception as e:
    log("strings err: %r" % e)

log("Keyword hits:")
for k in keys:
    lst = found.get(k)
    if lst:
        log("  %s: %d hits" % (k.decode("ascii", "replace"), len(lst)))
        for ea, sv in lst[:15]:
            log("    0x%08X %r" % (ea, sv[:80]))
            if len(lst) > 15:
                log("    ... (%d more)" % (len(lst) - 15))

# 4. 节区
log("\n[4] SEGMENTS")
for s in idautils.Segments():
    seg = ida_segment.getseg(s)
    if seg:
        log("  0x%08X - 0x%08X %s" % (s, idc.get_segm_end(s), idc.get_segm_name(s)))

log("\n=== DONE ===")
idc.save_database("", 0)
