# -*- coding: utf-8 -*-
"""90US终末之光 hit stop 研究 R19：类 101（ATK 卡肉）/类 174（伤害反馈）行为体 + 冻结进度常数
库: DFO_hitstop.i64 (主库只读副本)
输出: E:\\DOF LX\\90US终末之光-DLL\\打击感研究\\out\\hs90us_19.log
目标:
  1) dump flt_3654DD8（场景冻结/击杀特写共享常数）+ sub_2C73B00（冻结进度原语）定性
  2) dump vtable off_39BA9AC（类 101 ATK hit-lag，R17 机械验证）全槽 → 逐槽反编译
     → 裁决与 90CN 承前分析（vtable off_39BAB0C 族）的归属矛盾
  3) dump vtable off_387681C（类 174 伤害缩放反馈）全槽 → 反编译（发散: 伤害反馈与连击交互）
"""
import idaapi, idautils, ida_hexrays, ida_funcs, ida_name, ida_bytes
import struct

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_19.log"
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

w("#" * 80)
w("# 90US hit stop R19: class 101 (ATK hit-lag) & 174 (damage feedback) bodies + freeze constants")
w("#" * 80)

# 1) 常数 + 冻结进度原语
w("\n## 1. constants + freeze progress primitive")
for ea, lbl in ((0x3654DD8, "flt_3654DD8"),):
    v = ida_bytes.get_dword(ea)
    f = struct.unpack("<f", struct.pack("<I", v))[0]
    w(f"  {lbl} @ {ea:#x}: raw {v:#010x} = float {f!r}")
w("  --- sub_2C73B00 (freeze progress primitive, used by scene-freeze apply) ---")
dec(0x2C73B00, maxlines=150)

# 2) 类 101 ATK hit-lag
dump_vt(0x39BA9AC, "2. ATK hit-lag class 101 (R17 verified ctor sub_1F65F20)", max_dec=14)

# 3) 类 174 伤害缩放反馈
dump_vt(0x387681C, "3. damage feedback class 174 (ctor sub_1203730)", max_dec=12)

log.close()
idaapi.qexit(0)
