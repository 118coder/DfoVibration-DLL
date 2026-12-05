# -*- coding: utf-8 -*-
"""90US终末之光 hit stop 研究 R2：hit-lag 管理器 15 通道键普查 → 通道语义总表
库: DFO_hitstop.i64 (主库只读副本)
输出: E:\\DOF LX\\90US终末之光-DLL\\打击感研究\\out\\hs90us_2.log
方法:
  1) 反编译 sub_11D0100（通道获取原语）/ sub_11CF460（通道写入器）的全部调用者，
     正则抽取调用点常量参数（键/通道号/模式），按键值聚类
  2) 反编译 sub_1E50550/sub_1E576C0（受方/攻方计算器）调用者，抽变体号 a4
  3) sub_1E5C180 哨兵包装器调用者（-65535 家族）
  4) 效应实例 id 直调工厂 sub_10B0350 的调用者常量分布（确认 13/61/101/134/174/206 之外的战斗族）
"""
import idaapi, idautils, ida_hexrays, ida_funcs, ida_name, re

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_2.log"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")

def dec_str(ea):
    try:
        f = ida_funcs.get_func(ea)
        if not f:
            return None
        cf = ida_hexrays.decompile(f)
        return str(cf) if cf else None
    except Exception:
        return None

def caller_census(target, label, maxcallers=400):
    """反编译 target 的全部调用者，抽取调用点及其实参常量"""
    w(f"\n## census: {label} ({target:#x})")
    callers = {}
    for x in idautils.XrefsTo(target):
        f = ida_funcs.get_func(x.frm)
        if not f:
            continue
        callers[f.start_ea] = True
    w(f"  unique caller functions: {len(callers)}")
    for fea in sorted(callers):
        s = dec_str(fea)
        if s is None:
            w(f"  [{fea:#x}] decompile failed")
            continue
        hits = []
        for m in re.finditer(re.escape(ida_name.get_name(target) or f"sub_{target:X}") + r"\s*\(([^;]*)\)", s):
            hits.append(m.group(0)[:200])
        if not hits:
            # 名称可能不同，退而打印提及
            hits = [l.strip()[:200] for l in s.splitlines() if hex(target)[2:].upper() in l.upper()]
        w(f"  --- caller {fea:#x} ({ida_name.get_name(fea)}) : {len(hits)} call sites")
        for h in hits[:12]:
            w(f"      {h}")
    return callers

w("#" * 80)
w("# 90US hit stop R2: manager channel key census")
w("#" * 80)

# 1) 通道获取原语与通道写入器的调用者常量普查
caller_census(0x11D0100, "channel acquire primitive sub_11D0100")
caller_census(0x11CF460, "channel writer sub_11CF460")

# 2) 受方/攻方计算器调用者（变体号 a4）
caller_census(0x1E50550, "victim calculator sub_1E50550")
caller_census(0x1E576C0, "attacker calculator sub_1E576C0")

# 3) 哨兵包装器调用者（-65535 家族）
caller_census(0x1E5C180, "sentinel wrapper sub_1E5C180")

# 4) 工厂直调者常量分布（效应实例 id）——只抽调用行
w("\n## census: factory sub_10B0350 call-site ids")
ids = {}
cnt = 0
for x in idautils.XrefsTo(0x10B0350):
    f = ida_funcs.get_func(x.frm)
    if not f:
        continue
    s = dec_str(f.start_ea)
    if s is None:
        continue
    for m in re.finditer(r"sub_10B0350\s*\(\s*[a-zA-Z_0-9]+\s*,\s*(\d+)", s):
        k = int(m.group(1))
        ids.setdefault(k, []).append(f.start_ea)
    cnt += 1
w(f"  callers scanned: {cnt}")
for k in sorted(ids):
    w(f"  id={k} ({hex(k)}): {len(ids[k])} callers, e.g. {[hex(a) for a in ids[k][:6]]}")

log.close()
idaapi.qexit(0)
