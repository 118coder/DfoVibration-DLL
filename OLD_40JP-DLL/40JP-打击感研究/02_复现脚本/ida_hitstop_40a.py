# -*- coding: utf-8 -*-
# 第40轮A+38轮A 合并:
# A: PVP 分支 sub_433E90 / sub_42C710 反编译 (PVP 与刷图的速率/表现差异)
# B: 渲染基建: sub_418DD0(图像工厂)虚表 -> vt+156 槽实现; 纹理管理器 dword_8F84BC 类 vt+56
# C: burn rand 闭案上下文(sub_4D71B0 内 +124==2 rand 段)
import idaapi, idautils, idc, ida_funcs, ida_bytes, ida_hexrays

def log(s):
    with open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_40a.log", "a", encoding="utf-8") as f:
        f.write(s + "\n")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_40a.log", "w").close()

def decompile_at(ea, tag, maxlines=260):
    log("### DECOMPILE %08X (%s)" % (ea, tag))
    log("=" * 60)
    try:
        cf = ida_hexrays.decompile(ea)
        if cf:
            txt = str(cf).split("\n")
            log("\n".join(txt[:maxlines]))
            if len(txt) > maxlines:
                log("(...truncated %d lines)" % len(txt))
        else:
            log("(failed)")
    except Exception as e:
        log("(exception %s)" % e)
    log("")

def vtable_of(fea):
    seg = idaapi.get_segm_by_name(".rdata")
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

for fea in (0x433E90, 0x42C710):
    f = ida_funcs.get_func(fea)
    decompile_at(fea, "A. PVP分支 sub_%X size=%d" % (fea, f.size() if f else -1), 200)

log("### B1. vtable of sub_418DD0 (图像对象类)")
r = vtable_of(0x418DD0)
log(str(r))
if r:
    vt, idx = r
    # vt+156 -> slot 39
    fea = ida_bytes.get_dword(vt + 156)
    log("vt+156 (slot 39) = %08X" % fea)
    if ida_funcs.get_func(fea):
        decompile_at(fea, "B1. 图像对象 vt+156 绘制槽实现", 220)
    # 列出该虚表槽位概览(0..60)
    for s in range(0, 61):
        d = ida_bytes.get_dword(vt + s * 4)
        if not (0x401000 <= d < 0x680000 and ida_funcs.get_func(d)):
            break
    log("vtable %08X spans >= %d slots" % (vt, s))
log("")

log("### B2. vtable of texture manager (dword_8F84BC)")
# 找写入 dword_8F84BC 的构造点太绕; 直接反编译 sub_4BC700(纹理id获取) 与 8F84BC 附近构造
decompile_at(0x4BC700, "B2. sub_4BC700 纹理id获取", 120)
log("### B3. writers of dword_8F84BC:")
for x in idautils.XrefsTo(0x8F84BC):
    f = ida_funcs.get_func(x.frm)
    log("  %08X in %s" % (x.frm, ("%08X" % f.start_ea) if f else "data"))
log("")

log("done")
idc.qexit(0)
