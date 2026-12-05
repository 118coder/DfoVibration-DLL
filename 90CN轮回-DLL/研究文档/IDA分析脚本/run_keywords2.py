# -*- coding: utf-8 -*-
import idaapi, idautils, idc

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_keywords2.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

# camelCase / 各类变体子串 (游戏字段名风格: aerialComboRemainDamage)
SUBSTRS = [
    "finalKill", "lastKill", "FinalKill", "LastKill",
    "armorBreak", "ArmorBreak", "breakArmor", "armorBroken",
    "buffBonus", "BuffBonus", "buffStack", "buffCount", "BuffStack",
    "critical", "Critical", "critHit", "CritHit", "crit", "Crit",
    "counter", "Counter", "counterHold", "counterAtk", "CounterHold",
    "nearMiss", "NearMiss", "nearMissed", "dodge", "Dodge", "evade",
    "backAttack", "BackAttack", "backAtk", "backHit", "BackHit",
    "ghostFrame", "GhostFrame", "invincible", "Invincible", "iframe",
    "killPoint", "KillPoint", "scorePoint", "ScorePoint", "killScore",
    "combo", "Combo", "comboCount", "comboHit", "ComboCount",
    "aerial", "Aerial", "airCombo", "AirCombo",
    "damagePercent", "RemainDamage",
]

w("=== 全面搜索评分字段名字符串 (camelCase 等) ===")
w("")
seen = set()
results = []
for s in idautils.Strings():
    txt = str(s)
    tl = txt.lower()
    for kw in SUBSTRS:
        if kw.lower() in tl:
            key = (s.ea, txt)
            if key not in seen:
                seen.add(key)
                results.append((s.ea, txt))
            break

# 按地址排序输出
results.sort()
w(f"共 {len(results)} 个匹配:")
for ea, txt in results:
    w(f"  0x{ea:08X}: '{txt[:70]}'")
    xr = list(idautils.XrefsTo(ea))
    if xr:
        fns = set(idc.get_func_name(x.frm) for x in xr)
        w(f"     xrefs={len(xr)} funcs={list(fns)[:5]}")

log.close()
print("DONE")
