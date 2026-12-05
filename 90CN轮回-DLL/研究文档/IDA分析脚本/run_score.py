# -*- coding: utf-8 -*-
"""英文关键词搜索: 评分系统字符串(Combo/Critical/Excellent/评级等)"""
import ida_auto, ida_bytes, idautils, ida_funcs, idc

LOG = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_score.txt"

def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")

ida_auto.auto_wait()
log("=== SCORE STRINGS (English) ===")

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

KEYS = [
    b"Combo", b"combo", b"COMBO",
    b"Critical", b"CRITICAL",
    b"Excellent", b"EXCELLENT",
    b"Great", b"GREAT",
    b"Good", b"GOOD",
    b"Back Attack", b"BACK",
    b"Guard Break", b"GUARD",
    b"Perfect", b"PERFECT",
    b"Final Blow", b"FINAL",
    b"SSS", b"dungeon_score", b"score", b"Score",
    b"Rating", b"rating",
    b"Break", b"BREAK",
    b"Damage", b"damage",
]

for k in KEYS:
    hits = find_ascii(0x00401000, 0x04180000, k)
    if hits:
        log("\n[%s] %d hits" % (k.decode(), len(hits)))
        for ea in hits[:10]:
            xr = []
            for x in idautils.XrefsTo(ea, 0):
                fn = ida_funcs.get_func(x.frm)
                xr.append("%s(%08X)" % (ida_funcs.get_func_name(x.frm) if fn else "?", x.frm))
            log("  str 0x%08X refs: %s" % (ea, ", ".join(xr[:6])))

log("\n=== DONE ===")
idc.save_database("", 0)
