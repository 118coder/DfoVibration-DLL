# -*- coding: utf-8 -*-
# 第33轮H: 枚举消费点定位。
# A: sub_494680(解析器)调用者  B: .data/.bss 扫 0x6C19E8(管理器虚表)=管理器全局
# C: .text 扫 FF 5x 1C (call [reg+1Ch]=vt+28状态设置) 调用点聚类
# D: 反编译聚类中最像"混合模式应用器"的函数
import idaapi, idautils, idc, ida_funcs, ida_bytes, ida_hexrays, ida_segment

def log(s):
    with open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_33h.log", "a", encoding="utf-8") as f:
        f.write(s + "\n")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_33h.log", "w").close()

# ---------- A. 解析器调用者 ----------
log("### A. callers of sub_494680 (.ani parser)")
for x in idautils.XrefsTo(0x494680):
    f = ida_funcs.get_func(x.frm)
    if f:
        log("  from %08X in func %08X (size=%d)" % (x.frm, f.start_ea, f.size()))
    else:
        log("  from %08X (no func)" % x.frm)
log("")

# ---------- B. 管理器全局（vtable 0x6C19E8 的存储点） ----------
log("### B. .data/.bss dwords == 0x6C19E8")
for seg_ea in idautils.Segments():
    seg = ida_segment.getseg(seg_ea)
    nm = ida_segment.get_segm_name(seg)
    if nm not in (".data", ".bss", ".rdata"):
        continue
    ea = seg.start_ea
    while ea < seg.end_ea - 4:
        if ida_bytes.get_dword(ea) == 0x6C19E8:
            log("  %s %08X" % (nm, ea))
        ea += 4
log("")

# ---------- C. call [reg+0x1C] 调用点聚类 ----------
log("### C. call [reg+1Ch] sites (vt+28 SetRenderState wrapper)")
seg = idaapi.get_segm_by_name(".text")
tstart, tend = seg.start_ea, seg.end_ea
site_funcs = {}
ea = tstart
while ea < tend - 3:
    b0 = ida_bytes.get_byte(ea)
    b1 = ida_bytes.get_byte(ea + 1)
    b2 = ida_bytes.get_byte(ea + 2)
    if b0 == 0xFF and 0x50 <= b1 <= 0x57 and b1 != 0x54 and b2 == 0x1C:
        f = ida_funcs.get_func(ea)
        if f:
            site_funcs.setdefault(f.start_ea, []).append(ea)
        ea += 3
    else:
        ea += 1
log("functions with call [reg+1Ch]: %d" % len(site_funcs))
for fea, sites in sorted(site_funcs.items(), key=lambda kv: -len(kv[1])):
    f = ida_funcs.get_func(fea)
    log("  func %08X size=%d sites=%d" % (fea, f.size(), len(sites)))
log("")

# ---------- D. 反编译候选 ----------
# 规则: 拥有>=3个调用点且大小 100..20000 的函数(混合模式应用器要多状态多次设)
cands = [(f, s) for f, s in site_funcs.items() if len(s) >= 3]
cands.sort(key=lambda kv: -len(kv[1]))
for fea, sites in cands[:6]:
    f = ida_funcs.get_func(fea)
    log("### DECOMPILE %08X (D. vt+28 caller, sites=%d, size=%d)" % (fea, len(sites), f.size()))
    log("=" * 60)
    try:
        cf = ida_hexrays.decompile(fea)
        if cf:
            txt = str(cf).split("\n")
            log("\n".join(txt[:300]))
            if len(txt) > 300:
                log("(...truncated, %d lines)" % len(txt))
        else:
            log("(failed)")
    except Exception as e:
        log("(exception %s)" % e)
    log("")

log("done")
idc.qexit(0)
