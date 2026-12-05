# -*- coding: utf-8 -*-
# 第34轮H: call [reg+3D8h] disp32 编码补扫 (FF 90-97 D8 03 00 00) = vt+984 千分值速度setter调用者
import idaapi, idc, ida_funcs, ida_hexrays

def log(s):
    with open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_34h.log", "a", encoding="utf-8") as f:
        f.write(s + "\n")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_34h.log", "w").close()

seg_t = idaapi.get_segm_by_name(".text")
tstart, tend = seg_t.start_ea, seg_t.end_ea
site_funcs = {}
ea = tstart
while ea < tend - 5:
    b0 = ida_bytes.get_byte(ea)
    b1 = ida_bytes.get_byte(ea + 1)
    b2 = ida_bytes.get_byte(ea + 2)
    if b0 == 0xFF and 0x90 <= b1 <= 0x97 and b1 != 0x94 and b2 == 0xD8 \
       and ida_bytes.get_byte(ea + 3) == 0x03 and ida_bytes.get_byte(ea + 4) == 0x00 and ida_bytes.get_byte(ea + 5) == 0x00:
        f = ida_funcs.get_func(ea)
        if f:
            site_funcs.setdefault(f.start_ea, []).append(ea)
        ea += 6
    else:
        ea += 1
log("### call [reg+3D8h] disp32 sites: %d functions" % len(site_funcs))
for fea, sites in sorted(site_funcs.items(), key=lambda kv: -len(kv[1])):
    f = ida_funcs.get_func(fea)
    log("  func %08X size=%d sites=%d at %s" % (fea, f.size(), len(sites), ",".join("%08X" % s for s in sites)))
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
        hits = [i for i, l in enumerate(txt) if "3D8" in l]
        shown = set()
        for i in hits:
            for j in range(max(0, i - 14), min(len(txt), i + 5)):
                if j not in shown:
                    shown.add(j)
                    log("%5d: %s" % (j, txt[j]))
            log("   ---")
    else:
        log("\n".join(txt[:180]))
    log("")

log("done")
idc.qexit(0)
