# R22: stat-query consumer census -> locate attack-speed(stat 2) -> animation-rate application point
import idaapi, ida_hexrays, ida_lines, ida_funcs, idautils, idc, re

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_22.log"
f = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    f.write(str(s) + "\n")

def dec(ea, maxlines=250):
    w("===== 0x%x decompile =====" % ea)
    try:
        cf = ida_hexrays.decompile(ea)
        if cf is None:
            w("  [decompile returned None]")
        else:
            n = 0
            for sl in cf.get_pseudocode():
                w("  " + ida_lines.tag_remove(sl.line))
                n += 1
                if n >= maxlines:
                    w("  ... (truncated at %d lines)" % maxlines)
                    break
    except Exception as e:
        w("  [Hexrays fail: %r]" % (e,))
    w("===== end 0x%x =====" % ea)

def region(ea):
    if 0x89C000 <= ea < 0x8AD000:
        return "ANIM"
    if 0x16E0000 <= ea < 0x1710000:
        return "STAGE"
    if 0x1CC0000 <= ea < 0x1E70000:
        return "BATTLE"
    if 0x8A0000 <= ea < 0x8B0000:
        return "ANIM2"
    return ""

def prev_lines(ea, n=3):
    out = []
    cur = ea
    for _ in range(n):
        cur = idc.prev_head(cur)
        if cur == idaapi.BADADDR:
            break
        s = ida_lines.generate_disasm_line(cur, 0)
        if s:
            out.append("0x%x: %s" % (cur, ida_lines.tag_remove(s)))
    return " | ".join(reversed(out))

idaapi.auto_wait()
try:
    ida_hexrays.init_hexrays_plugin()
except Exception:
    pass

w("#" * 80)
w("# 90US hit stop R22: stat-query (sub_1ABFB00) consumer census -> attack-speed -> animation rate")
w("#" * 80)

w("")
w("## 1. all callers of stat query sub_1ABFB00, grouped by function")
groups = {}
for x in idautils.CodeRefsTo(0x1ABFB00, 0):
    fn = ida_funcs.get_func(x)
    if not fn:
        continue
    fea = fn.start_ea
    groups.setdefault(fea, []).append(x)
for fea in sorted(groups):
    sites = groups[fea]
    rg = region(fea)
    w("  %s sub_0x%x (%d call sites)" % (("[" + rg + "]") if rg else "[other]", fea, len(sites)))
    for s in sites[:6]:
        w("    site 0x%x: %s" % (s, prev_lines(s, 3)))
w("  total functions calling stat query: %d" % len(groups))

w("")
w("## 2. stat-2 (attack speed) call sites: push 2 / mov imm 2 in preceding lines")
stat2_funcs = []
for fea in sorted(groups):
    hits = 0
    for s in groups[fea]:
        ctx = prev_lines(s, 3)
        if re.search(r"\b(push\s+2\b|,\s*2$|,\s*2\s*\|)", ctx):
            hits += 1
    if hits:
        stat2_funcs.append((fea, hits))
        rg = region(fea)
        w("  %s sub_0x%x: %d likely stat-2 sites" % (("[" + rg + "]") if rg else "[other]", fea, hits))

w("")
w("## 3. decompile animation/stage-region stat consumers (up to 6, 250 lines each)")
targets = []
for fea, _ in stat2_funcs:
    if region(fea) in ("ANIM", "ANIM2", "STAGE"):
        targets.append(fea)
for fea in targets[:6]:
    w("")
    w("--- sub_0x%x [%s] ---" % (fea, region(fea)))
    dec(fea, 250)

w("")
w("## 4. fallback: any stat-query caller in anim regions regardless of arg visibility")
for fea in sorted(groups):
    rg = region(fea)
    if rg in ("ANIM", "ANIM2", "STAGE") and fea not in targets:
        w("  additional: sub_0x%x [%s] (%d sites)" % (fea, rg, len(groups[fea])))
        if len(targets) < 9:
            targets.append(fea)
            w("")
            dec(fea, 250)

f.close()
qexit(0)
