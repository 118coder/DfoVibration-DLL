# -*- coding: utf-8 -*-
"""90US终末之光 hit stop 研究 R18：场景冻结（类 206）与击杀特写（类 134）行为体解码
库: DFO_hitstop.i64 (主库只读副本)
输出: E:\\DOF LX\\90US终末之光-DLL\\打击感研究\\out\\hs90us_18.log
目标:
  1) dump vtable off_39C121C（类 206 场景冻结）全槽 → 逐槽反编译 → 冻结全场的执行语义
  2) dump vtable off_39BE7DC（类 134 击杀特写）全槽 → 逐槽反编译（抽前 12 个有效槽，函数太大时截断）
  3) 发散: 两者的槽签名与子类 C（hit-lag）/类 13（硬直）对比——四种"卡肉家族"组件的模板差异
"""
import idaapi, idautils, ida_hexrays, ida_funcs, ida_name, ida_bytes

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_18.log"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")

def dec(ea, maxlines=400000):
    try:
        f = ida_funcs.get_func(ea)
        if not f:
            w(f"  [{ea:#x}] no func")
            return
        cf = ida_hexrays.decompile(f)
        if cf is None:
            w(f"  [{ea:#x}] decompile failed")
            return
        s = str(cf)
        lines = s.splitlines()
        w(f"===== {ea:#x} ({ida_name.get_name(ea)}) decompile ({len(lines)} lines) =====")
        for l in lines[:maxlines]:
            w(l)
        w(f"===== end {ea:#x} =====")
    except Exception as e:
        w(f"  [{ea:#x}] EXC {e}")

def is_func(ea):
    f = ida_funcs.get_func(ea)
    return f is not None and f.start_ea == ea

def dump_vt(VT, label, max_dec=14, maxlines=250):
    w(f"\n## {label} vtable {VT:#x} slots")
    slots = []
    for i in range(32):
        ea = VT + 4 * i
        v = ida_bytes.get_dword(ea)
        nm = ida_name.get_name(v) if is_func(v) else ""
        w(f"  +{4*i:#06x} @ {ea:#x}: {v:#010x} {('func ' + nm) if nm else ''}")
        if nm and not nm.startswith("nullsub") and "DoNothing" not in nm and "SkipUnknownEnum" not in nm and not nm.startswith("?"):
            slots.append((i, v, nm))
    w(f"  real slots: {len(slots)}")
    n = 0
    for i, v, nm in slots:
        if n >= max_dec:
            w(f"  ... (skipped slot +{4*i:#06x} {nm})")
            continue
        w(f"\n  --- slot +{4*i:#06x}: {nm} ---")
        dec(v, maxlines=maxlines)
        n += 1
    return slots

w("#" * 80)
w("# 90US hit stop R18: scene-freeze (206) & kill-cam (134) behavior bodies")
w("#" * 80)

s206 = dump_vt(0x39C121C, "1. scene-freeze class 206", max_dec=14)
s134 = dump_vt(0x39BE7DC, "2. kill-cam class 134", max_dec=12, maxlines=200)

w("\n## 3. signature comparison (divergent)")
w(f"  scene-freeze real slots: {len(s206)}")
w(f"  kill-cam real slots: {len(s134)}")

log.close()
idaapi.qexit(0)
