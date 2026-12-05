# -*- coding: utf-8 -*-
# 第34轮J: sub_495310 虚表槽位 -> 双编码扫描调用者 -> 统计聚合器
import idaapi, idc, ida_funcs, ida_bytes, ida_hexrays

def log(s):
    with open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_34j.log", "a", encoding="utf-8") as f:
        f.write(s + "\n")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_34j.log", "w").close()

seg = idaapi.get_segm_by_name(".rdata")
hits = []
ea = seg.start_ea
while ea < seg.end_ea - 4:
    if ida_bytes.get_dword(ea) == 0x495310:
        hits.append(ea)
    ea += 4
log("### slots holding 00495310: %d" % len(hits))
offs = set()
for h in hits[:5]:
    log("  at %08X" % h)
# 推断 vtable 起点: 0x6CBE3C 是 26d 已知槽
# 直接用已知槽算 offset: 找任意 vtable 中 495310 的位置对
# 用第一张 creature 虚表 0x6CBAC4 系: 它含 495A10@246; 找 495310 在同表的槽
sample = 0x6CBAC4
idx = 0
while True:
    d = ida_bytes.get_dword(sample + idx * 4)
    if d == 0x495310:
        break
    if not (0x401000 <= d < 0x680000):
        idx = -1
        break
    idx += 1
    if idx > 600:
        idx = -1
        break
log("### in sample vtable %08X: 00495310 at slot %d (+%d = 0x%X)" % (sample, idx, idx * 4, idx * 4))
off = idx * 4
if off <= 0 or off > 0xFFF:
    log("bad offset"); idc.qexit(0)

seg_t = idaapi.get_segm_by_name(".text")
tstart, tend = seg_t.start_ea, seg_t.end_ea
site_funcs = {}
ea = tstart
lo = off & 0xFF
hi = (off >> 8) & 0xFF
while ea < tend - 5:
    b0 = ida_bytes.get_byte(ea)
    b1 = ida_bytes.get_byte(ea + 1)
    if b0 == 0xFF and 0x50 <= b1 <= 0x57 and b1 != 0x54:
        b2 = ida_bytes.get_byte(ea + 2)
        if hi == 0 and b2 == lo:
            f = ida_funcs.get_func(ea)
            if f:
                site_funcs.setdefault(f.start_ea, []).append(ea)
            ea += 3
            continue
    if b0 == 0xFF and 0x90 <= b1 <= 0x97 and b1 != 0x94:
        b2 = ida_bytes.get_byte(ea + 2)
        b3 = ida_bytes.get_byte(ea + 3)
        b4 = ida_bytes.get_byte(ea + 4)
        b5 = ida_bytes.get_byte(ea + 5)
        if b2 == lo and b3 == hi and b4 == 0 and b5 == 0:
            f = ida_funcs.get_func(ea)
            if f:
                site_funcs.setdefault(f.start_ea, []).append(ea)
            ea += 6
            continue
    ea += 1
log("### call [reg+%Xh] sites: %d functions" % (off, len(site_funcs)))
for fea, sites in sorted(site_funcs.items(), key=lambda kv: -len(kv[1])):
    f = ida_funcs.get_func(fea)
    log("  func %08X size=%d sites=%d" % (fea, f.size(), len(sites)))
log("")
for fea, sites in sorted(site_funcs.items(), key=lambda kv: -len(kv[1]))[:6]:
    f = ida_funcs.get_func(fea)
    try:
        cf = ida_hexrays.decompile(fea)
        txt = str(cf).split("\n")
    except Exception as e:
        txt = ["(exception %s)" % e]
    log("### DECOMPILE %08X (size=%d, %d lines)" % (fea, f.size(), len(txt)))
    if f.size() > 6000:
        pat = "+%Xh" % off
        hits2 = [i for i, l in enumerate(txt) if pat in l or "495310" in l]
        shown = set()
        for i in hits2:
            for j in range(max(0, i - 16), min(len(txt), i + 6)):
                if j not in shown:
                    shown.add(j)
                    log("%5d: %s" % (j, txt[j]))
            log("   ---")
    else:
        log("\n".join(txt[:170]))
    log("")

log("done")
idc.qexit(0)
