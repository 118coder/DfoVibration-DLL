# -*- coding: utf-8 -*-
"""90US终末之光 hit stop 研究 R12：收尾验证轮
库: DFO_hitstop.i64 (主库只读副本)
输出: E:\\DOF LX\\90US终末之光-DLL\\打击感研究\\out\\hs90us_12.log
目标:
  1) dump 关键常数: flt_3DFD6F8 / flt_3650DCC / dbl_377AFF8 / qword_3667E80（帧率目标间隔）
  2) sub_1E58D70（通道速率读取器）+ sub_1E9B200（键态发布）+ sub_1E83E50 定性
  3) 类 383 特效对象: 从 sub_10B0350 工厂内部找类 383 的构造/虚表 → vt+128/vt+132 实现体
  4) sub_16E7A50 / sub_16E7CB0（266 键态辅助）
"""
import idaapi, idautils, ida_hexrays, ida_funcs, ida_name, ida_bytes
import struct

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_12.log"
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

def dump_float(ea, label):
    v = ida_bytes.get_dword(ea)
    f = struct.unpack("<f", struct.pack("<I", v))[0]
    w(f"  {label} @ {ea:#x}: raw {v:#010x} = float {f!r}")

def dump_double(ea, label):
    lo = ida_bytes.get_dword(ea)
    hi = ida_bytes.get_dword(ea + 4)
    d = struct.unpack("<d", struct.pack("<II", lo, hi))[0]
    w(f"  {label} @ {ea:#x}: raw {hi:#010x}{lo:#010x} = double {d!r}")

w("#" * 80)
w("# 90US hit stop R12: constants + helper semantics + class-383 vtable bodies")
w("#" * 80)

# 1) 常数
w("\n## 1. constants")
dump_float(0x3DFD6F8, "flt_3DFD6F8 (decay base)")
dump_float(0x3650DCC, "flt_3650DCC (shared scale)")
dump_double(0x377AFF8, "dbl_377AFF8 (complement scale)")
dump_double(0x3667E80, "qword_3667E80 (frame target interval)")

# 2) 辅助函数
w("\n## 2. helpers")
w("  --- sub_1E58D70 (channel-rate reader) ---")
dec(0x1E58D70, maxlines=150)
w("  --- sub_1E9B200 (key-state publish) ---")
dec(0x1E9B200, maxlines=200)
w("  --- sub_1E83E50 ---")
dec(0x1E83E50, maxlines=100)
w("  --- sub_16E7A50 / sub_16E7CB0 (266-key helpers) ---")
dec(0x16E7A50, maxlines=100)
dec(0x16E7CB0, maxlines=100)

# 3) 类 383: 工厂内部
w("\n## 3. class 383 effect object via factory sub_10B0350")
dec(0x10B0350, maxlines=300)
# 找类 383 的虚表: 扫 .rdata 中被 0x17F 引用附近不可行——改为反编译 sub_15AF2B0 (接线函数) 与工厂调用者路径
w("  --- sub_15AF2B0 (wiring 87/265) ---")
dec(0x15AF2B0, maxlines=200)

log.close()
idaapi.qexit(0)
