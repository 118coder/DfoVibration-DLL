# -*- coding: utf-8 -*-
# 第34轮G: sub_495A10(千分值速度setter)虚表槽位 -> call [reg+slot*4] 调用者 = 统计侧
import idaapi, idautils, idc, ida_funcs, ida_bytes, ida_hexrays, ida_segment

def log(s):
    with open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_34g.log", "a", encoding="utf-8") as f:
        f.write(s + "\n")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_34g.log", "w").close()

# 1. 虚表定位
seg = idaapi.get_segm_by_name(".rdata")
slots = []
ea = seg.start_ea
while ea < seg.end_ea - 4:
    if ida_bytes.get_dword(ea) == 0x495A10:
        vt = ea
        while vt - 4 >= seg.start_ea:
            d = ida_bytes.get_dword(vt - 4)
            if 0x401000 <= d < 0x680000 and ida_funcs.get_func(d):
                vt -= 4
            else:
                break
        slots.append((vt, (ea - vt) // 4))
    ea += 4
log("### vtables holding 00495A10: " + ", ".join("%08X slot %d (+%d)" % (v, s, s * 4) for v, s in slots))

# 2. 对每个槽位扫 call [reg+off]
seg_t = idaapi.get_segm_by_name(".text")
tstart, tend = seg_t.start_ea, seg_t.end_ea
for vt, slot in slots:
    off = slot * 4
    lo, hi = off & 0xFF, (off >> 8) & 0xFF
    log("### call [reg+%Xh] sites (vtable %08X slot %d):" % (off, vt, slot))
    site_funcs = {}
    ea = tstart
    while ea < tend - 3:
        b0 = ida_bytes.get_byte(ea)
        b1 = ida_bytes.get_byte(ea + 1)
        b2 = ida_bytes.get_byte(ea + 2)
        if b0 == 0xFF and 0x50 <= b1 <= 0x57 and b1 != 0x54 and b2 == lo and hi == 0:
            f = ida_funcs.get_func(ea)
            if f:
                site_funcs.setdefault(f.start_ea, []).append(ea)
            ea += 3
        else:
            ea += 1
    for fea, sites in sorted(site_funcs.items(), key=lambda kv: -len(kv[1])):
        f = ida_funcs.get_func(fea)
        log("  func %08X size=%d sites=%d" % (fea, f.size(), len(sites)))
    # 3. 反编译 top3
    for fea, sites in sorted(site_funcs.items(), key=lambda kv: -len(kv[1]))[:3]:
        f = ida_funcs.get_func(fea)
        if f.size() > 9000:
            try:
                cf = ida_hexrays.decompile(fea)
                txt = str(cf).split("\n")
                log("### DECOMPILE %08X (truncated to 495A10 contexts, total %d lines)" % (fea, len(txt)))
                hits = [i for i, l in enumerate(txt) if "495A10" in l or ("+%X" % off) in l]
                shown = set()
                for i in hits:
                    for j in range(max(0, i - 16), min(len(txt), i + 5)):
                        if j not in shown:
                            shown.add(j)
                            log("%5d: %s" % (j, txt[j]))
                    log("   ---")
            except Exception as e:
                log("(exception %s)" % e)
        else:
            log("### DECOMPILE %08X (size=%d)" % (fea, f.size()))
            try:
                cf = ida_hexrays.decompile(fea)
                log("\n".join(str(cf).split("\n")[:200]))
            except Exception as e:
                log("(exception %s)" % e)
        log("")

log("done")
idc.qexit(0)
