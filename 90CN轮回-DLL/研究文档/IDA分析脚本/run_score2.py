# -*- coding: utf-8 -*-
"""宽泛搜索: combo/rank/score + GBK中文 + UTF-16"""
import ida_auto, idautils, ida_funcs, ida_bytes, idc

LOG = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_report_score2.txt"

def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")

ida_auto.auto_wait()
log("=== REPORT SCORE SYSTEM 2 ===")

KEYS = [
    b"combo", b"Combo", b"COMBO", b"bonus", b"Bonus", b"rank", b"Rank", b"RANK",
    b"score", b"Score", b"SCORE", b"crit", b"Crit", b"back_attack", b"BreakAttack",
    b"GuardCrash", b"KillPoint", b"AirKill", b"Invincible", b"Dodge", b"PerfectDodge",
    b"\xc6\xc0\xb7\xd6",   # 评分 GBK
    b"\xc1\xac\xbb\xf7",   # 连击 GBK
    b"\xb1\xac\xbb\xf7",   # 暴击 GBK
    b"\xc6\xc6\xd5\xd0",   # 破招 GBK
    b"interface2", b"Interface2", b"sprite_interface", b"ui_combo",
]

def scan_ascii(a, b, targets):
    out = []
    cur = bytearray(); start = 0
    ea = a
    while ea < b:
        v = ida_bytes.get_byte(ea)
        if 0x20 <= v < 0x7F:
            if not cur: start = ea
            cur.append(v)
        else:
            for t in targets:
                if t in bytes(cur):
                    out.append((start, bytes(cur)))
                    break
            cur = bytearray()
        ea += 1
    return out

def scan_gbk(a, b, targets):
    out = []
    cur = bytearray(); start = 0
    ea = a
    while ea < b:
        v = ida_bytes.get_byte(ea)
        if v >= 0x80 or 0x20 <= v < 0x7F:
            if not cur: start = ea
            cur.append(v)
        else:
            for t in targets:
                if t in bytes(cur):
                    out.append((start, bytes(cur)))
                    break
            cur = bytearray()
        ea += 1
    return out

def scan_utf16(a, b, targets):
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
            for t in targets:
                if t in bytes(cur):
                    out.append((start, bytes(cur)))
                    break
            cur = bytearray()
            ea += 1
    return out

all_found = {}
for seg_a, seg_b in [(0x00401000, 0x05294000), (0x05374000, 0x053A9000),
                     (0x053AA000, 0x055C6000), (0x055C6000, 0x0571B000)]:
    for ea, s in scan_ascii(seg_a, seg_b, KEYS):
        all_found.setdefault("ascii", []).append((ea, s))
    for ea, s in scan_utf16(seg_a, seg_b, KEYS):
        all_found.setdefault("utf16", []).append((ea, s))
    for ea, s in scan_gbk(seg_a, seg_b, KEYS):
        all_found.setdefault("gbk", []).append((ea, s))

for k, lst in all_found.items():
    log("\n[%s] %d hits" % (k, len(lst)))
    for ea, s in lst[:40]:
        log("  0x%08X %r" % (ea, s[:100]))
        for x in idautils.XrefsTo(ea, 0):
            log("    -> 0x%08X (%s)" % (x.frm, ida_funcs.get_func_name(x.frm)))

log("\n=== DONE 2 ===")
idc.save_database("", 0)
