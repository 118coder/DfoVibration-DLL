# -*- coding: utf-8 -*-
# 第34轮: 攻速->动画速率聚合写者。
# A: sub_498EC0/498EF0/42A5F0 的虚表归属与直接调用者
# B: sub_432F40(终末速率应用器)反编译
# C: call [reg+3D0h/3D4h/3D8h](vt+976/980/984)调用点聚类=聚合器
# D: 反编译聚合器候选
import idaapi, idautils, idc, ida_funcs, ida_bytes, ida_hexrays, ida_segment

def log(s):
    with open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_34.log", "a", encoding="utf-8") as f:
        f.write(s + "\n")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_34.log", "w").close()

def decompile_at(ea, tag, maxlines=260):
    log("### DECOMPILE %08X (%s)" % (ea, tag))
    log("=" * 60)
    try:
        cf = ida_hexrays.decompile(ea)
        if cf:
            txt = str(cf).split("\n")
            log("\n".join(txt[:maxlines]))
            if len(txt) > maxlines:
                log("(...truncated, %d lines)" % len(txt))
        else:
            log("(failed)")
    except Exception as e:
        log("(exception %s)" % e)
    log("")

def vtable_of(fea):
    seg = idaapi.get_segm_by_name(".rdata")
    if not seg:
        return None
    ea = seg.start_ea
    while ea < seg.end_ea - 4:
        if ida_bytes.get_dword(ea) == fea:
            vt = ea
            while vt - 4 >= seg.start_ea:
                d = ida_bytes.get_dword(vt - 4)
                if 0x401000 <= d < 0x680000 and ida_funcs.get_func(d):
                    vt -= 4
                else:
                    break
            return vt, (ea - vt) // 4
        ea += 4
    return None

# ---------- A. 速率链函数的虚表归属 + 直接调用者 ----------
for fea, name in ((0x498EC0, "vt976千分值"), (0x498EF0, "vt980"), (0x42A5F0, "vt984"), (0x4A0650, "vt980落点"), (0x493D00, "速率写者主体")):
    r = vtable_of(fea)
    if r:
        log("### A. %s sub_%X in vtable %08X at slot %d (+%d)" % (name, fea, r[0], r[1], r[1] * 4))
    else:
        log("### A. %s sub_%X NOT in any .rdata vtable" % (name, fea))
    callers = set()
    for x in idautils.XrefsTo(fea):
        f = ida_funcs.get_func(x.frm)
        if f:
            callers.add((f.start_ea, f.size()))
    log("  direct callers: " + (", ".join("%08X(sz%d)" % c for c in sorted(callers)) or "none"))
log("")

# ---------- B. 终末应用器 ----------
decompile_at(0x432F40, "B. sub_432F40 终末速率应用器", 120)

# ---------- C. call [reg+3D0/3D4/3D8] 聚类 ----------
log("### C. call [reg+3D0h/3D4h/3D8h] sites (vt+976/980/984)")
seg = idaapi.get_segm_by_name(".text")
tstart, tend = seg.start_ea, seg.end_ea
site_funcs = {}
ea = tstart
while ea < tend - 3:
    b0 = ida_bytes.get_byte(ea)
    b1 = ida_bytes.get_byte(ea + 1)
    b2 = ida_bytes.get_byte(ea + 2)
    if b0 == 0xFF and 0x50 <= b1 <= 0x57 and b1 != 0x54 and b2 in (0xD0, 0xD4, 0xD8):
        f = ida_funcs.get_func(ea)
        if f:
            key = (f.start_ea, b2)
            site_funcs.setdefault(f.start_ea, []).append((ea, b2))
        ea += 3
    else:
        ea += 1
log("functions: %d" % len(site_funcs))
for fea, sites in sorted(site_funcs.items(), key=lambda kv: -len(kv[1])):
    f = ida_funcs.get_func(fea)
    tag = ",".join("%d x%d" % (b, sum(1 for _, bb in sites if bb == b)) for b in (0xD0, 0xD4, 0xD8) if any(bb == b for _, bb in sites))
    log("  func %08X size=%d sites: %s" % (fea, f.size(), tag))
log("")

# ---------- D. 反编译 top 聚合器(排除速率链自身) ----------
cands = [(f, s) for f, s in site_funcs.items() if f not in (0x493D00, 0x4A0650, 0x498EC0, 0x498EF0)]
cands.sort(key=lambda kv: -len(kv[1]))
for fea, sites in cands[:5]:
    f = ida_funcs.get_func(fea)
    decompile_at(fea, "D. 聚合器候选 sites=%d size=%d" % (len(sites), f.size()), 280)

log("done")
idc.qexit(0)
