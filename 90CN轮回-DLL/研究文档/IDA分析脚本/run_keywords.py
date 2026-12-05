# -*- coding: utf-8 -*-
import idaapi, idautils, idc, ida_bytes, ida_name

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_keywords.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

# 用户提供的评分事件英文关键词 (多种写法)
KEYWORDS = [
    "last kill", "last_kill", "lastkill", "LastKill", "LASTKILL",
    "armor break", "armor_break", "armorbreak", "ArmorBreak", "ARMORBREAK",
    "buff bonus", "buff_bonus", "buffbonus", "BuffBonus", "BUFFBONUS",
    "critical", "CRITICAL", "Critical",
    "counter hold", "counter_hold", "counterhold", "CounterHold",
    "near miss", "near_miss", "nearmiss", "NearMiss", "NEARMISS",
    "back attack", "back_attack", "backattack", "BackAttack", "BACKATTACK",
    "ghost frame", "ghost_frame", "ghostframe", "GhostFrame",
    "kill point", "kill_point", "killpoint", "KillPoint", "KILLPOINT",
    "combo bonus", "combo_bonus", "combobonus", "ComboBonus",
    "aerial", "AERIAL", "Aerial",
]

w("=== 搜索评分事件英文关键词 (字符串 + xref) ===")
w("")

found_any = False
for kw in KEYWORDS:
    # 二进制搜索关键字
    pattern = kw.encode('ascii')
    matches = []
    try:
        ea = ida_bytes.bin_search(0x401000, 0x5294000, pattern, None, len(pattern), 0)
        while ea != idc.BADADDR:
            matches.append(ea)
            ea = ida_bytes.bin_search(ea + 1, 0x5294000, pattern, None, len(pattern), 0)
    except Exception:
        pass
    if matches:
        found_any = True
        for ea in matches[:4]:
            # 字符串类型判断
            stype = idc.get_str_type(ea)
            s = idc.get_strlit_contents(ea, -1, stype)
            txt = s.decode('ascii', 'replace') if s else ''
            w(f"  '{kw}' @ 0x{ea:08X} type={stype} : '{txt[:60]}'")
            # xrefs 到该字符串
            for xr in idautils.XrefsTo(ea):
                w(f"     xref 0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
        w("")

if not found_any:
    w("  (无明文匹配, 可能加密在 dstr.dat)")

w("")
w("=== 用 idautils.Strings() 枚举所有 ASCII 字符串, 匹配关键词 (更全面) ===")
w("")
cnt = 0
for s in idautils.Strings():
    txt = str(s)
    for kw in KEYWORDS:
        if kw.lower() in txt.lower():
            w(f"  0x{s.ea:08X}: '{txt[:80]}'")
            for xr in idautils.XrefsTo(s.ea):
                w(f"     xref 0x{xr.frm:08X} func={idc.get_func_name(xr.frm)}")
            cnt += 1
            break
    if cnt > 60:
        w("  ...(截断)")
        break
if cnt == 0:
    w("  (无匹配)")

log.close()
print("DONE")
