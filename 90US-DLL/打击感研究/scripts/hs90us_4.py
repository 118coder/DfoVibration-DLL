# -*- coding: utf-8 -*-
"""90US终末之光 hit stop 研究 R4：连击系统全链 + 霸体家族 + 攻速链源头
库: DFO_hitstop.i64 (主库只读副本)
输出: E:\\DOF LX\\90US终末之光-DLL\\打击感研究\\out\\hs90us_4.log
目标:
  1) 连击计数 this+25860 的 7 个触点函数全量反编译（含 getter/setter 对、窗口逻辑）
  2) 评分/档位播音器 sub_1E2D840 全文（连击档位语义）
  3) 霸体吸收计数 this+32660 的 12 个触点函数反编译（小型优先）
  4) 总公式 sub_1E5B8D0 调用者清单 + 抽样反编译（看 a3 攻速加成的来源）
"""
import idaapi, idautils, ida_hexrays, ida_funcs, ida_name

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_4.log"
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

def xrefs(ea, label):
    w(f"\n### xrefs to {ea:#x} ({label})")
    n = 0
    callers = set()
    for x in idautils.XrefsTo(ea):
        fn = ida_funcs.get_func(x.frm)
        owner = ida_name.get_name(fn.start_ea) if fn else "?"
        if fn:
            callers.add(fn.start_ea)
        w(f"  {x.frm:#x} in {owner}")
        n += 1
    w(f"  total xrefs: {n}, unique callers: {len(callers)}")
    return callers

w("#" * 80)
w("# 90US hit stop R4: combo chain + super armor family + attack-speed source")
w("#" * 80)

# 1) 连击触点全量反编译
w("\n## 1. combo counter touch points")
for ea in [0x106A140, 0x1CB66C0, 0x1CB66D0, 0x1D22860, 0x2B60390, 0x2B66670]:
    w(f"\n### combo fn {ea:#x}")
    dec(ea)

# 2) 档位播音器
w("\n## 2. grade dispatcher sub_1E2D840")
dec(0x1E2D840)

# 3) 霸体触点（小型优先）
w("\n## 3. super armor touch points")
for ea in [0x229AAD0, 0x2422A00, 0x2422B20, 0x2429EB0, 0x22E6A20,
           0x22E8420, 0x2476D90, 0x257E260, 0x22AF1F0, 0x22B78E0,
           0x2448760, 0x251C7E0]:
    w(f"\n### superarmor fn {ea:#x}")
    dec(ea, maxlines=800)

# 4) 总公式调用者清单 + 抽样
w("\n## 4. total formula callers")
callers = xrefs(0x1E5B8D0, "total formula sub_1E5B8D0")
small = sorted([c for c in callers if ida_funcs.get_func(c) and ida_funcs.get_func(c).size() <= 4000])
w(f"  small callers to decompile: {[hex(a) for a in small[:8]]}")
for ea in small[:8]:
    w(f"\n### formula caller {ea:#x}")
    dec(ea)

log.close()
idaapi.qexit(0)
