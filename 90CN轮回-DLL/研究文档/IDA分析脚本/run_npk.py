# -*- coding: utf-8 -*-
"""定位 NPK 贴图加载代码: combo_bonus / dungeon_rank / dungeon_score"""
import ida_auto, ida_bytes, idautils, ida_funcs, ida_hexrays, idc

LOG = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_npk.txt"

def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")

ida_auto.auto_wait()
log("=== NPK SCAN ===")

def find_ascii(a, b, target):
    out = []
    cur = bytearray(); start = 0
    ea = a
    while ea < b:
        v = ida_bytes.get_byte(ea)
        if 0x20 <= v < 0x7F:
            if not cur: start = ea
            cur.append(v)
        else:
            if bytes(cur) == target:
                out.append(start)
            cur = bytearray()
        ea += 1
    return out

for name in [b"combo_bonus", b"dungeon_rank", b"dungeon_score",
             b"sprite_interface2_ui_comboeffect"]:
    hits = find_ascii(0x00401000, 0x04180000, name)
    log("\n[%s] %d hits" % (name.decode(), len(hits)))
    for ea in hits[:20]:
        log("  str 0x%08X" % ea)
        for x in idautils.XrefsTo(ea, 0):
            fn = ida_funcs.get_func(x.frm)
            fname = ida_funcs.get_func_name(x.frm) if fn else "?"
            log("    xref 0x%08X %s" % (x.frm, fname))

log("\n=== DONE ===")
idc.save_database("", 0)
