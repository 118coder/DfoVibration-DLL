# -*- coding: utf-8 -*-
"""90US终末之光 hit stop 研究 R8：帧冻结执行者最后锁定（基类 vtable 锚定）
库: DFO_hitstop.i64 (主库只读副本)
输出: E:\\DOF LX\\90US终末之光-DLL\\打击感研究\\out\\hs90us_8.log
目标:
  1) dump 订阅者基类 vtable off_365B494 全槽 → 建立基类槽位锚点集
  2) 全数据段扫描: 同一窗口内含 >=3 个基类槽位 + >=1 个动画区(0x89C000-0x8AD000)覆写槽
     的虚表 = 继承订阅者基类、覆写动画区实现的子类 → 帧冻结执行者
  3) sub_16EF690 延时派发入口全文（订阅者 vt 槽如何被调用）
  4) sub_1E57CE0 预算核算器(692行)全文 + 调用者清单 → 时间单位预算发放者
"""
import idaapi, idautils, ida_hexrays, ida_funcs, ida_name, ida_bytes, ida_segment

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_8.log"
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

def fname(v):
    if is_func(v):
        return ida_name.get_name(v)
    return ""

w("#" * 80)
w("# 90US hit stop R8: subclass lock via base-vtable anchor (frame-freeze executor)")
w("#" * 80)

BASE_VT = 0x365B494
ANIM_LO, ANIM_HI = 0x89C000, 0x8AD000

# 1) 基类 vtable 全槽 dump
w("\n## 1. base subscriber vtable off_365B494 slots")
base_slots = []
for i in range(36):
    ea = BASE_VT + 4 * i
    v = ida_bytes.get_dword(ea)
    nm = fname(v)
    w(f"  +{4*i:#06x} @ {ea:#x}: {v:#010x} {('func ' + nm) if nm else ''}")
    base_slots.append(v)

# 有区分度的锚点: 是函数、非 nullsub/DoNothing/protobuf 泛型
useful = set()
for v in base_slots:
    nm = fname(v)
    if nm and not nm.startswith("nullsub") and "DoNothing" not in nm and not nm.startswith("?"):
        useful.add(v)
w(f"  useful anchor slots: {len(useful)} of {len(base_slots)}")

# 2) 数据段扫描
w("\n## 2. data-segment scan: >=3 base slots + >=1 anim override in window")
seg = ida_segment.get_first_seg()
report_anchor = -1 << 60
total = 0
while seg:
    sname = ida_segment.get_segm_name(seg)
    if sname in (".text", ".icode"):
        seg = ida_segment.get_next_seg(seg.start_ea)
        continue
    start, end = seg.start_ea, seg.end_ea
    w(f"  scanning {sname}: {start:#x}-{end:#x} ({(end-start)//1024} KB)")
    # 单遍收集: 基类槽位出现点 + 动画区指针出现点
    useful_pos = []
    anim_pos = {}
    cur = start
    while cur < end - 4:
        v = ida_bytes.get_dword(cur)
        if v in useful:
            useful_pos.append(cur)
        elif ANIM_LO <= v < ANIM_HI and is_func(v):
            anim_pos[cur] = v
        cur += 4
    w(f"    base-slot hits: {len(useful_pos)}, anim ptrs: {len(anim_pos)}")
    # 每个基类槽位出现点: 窗口 [pos-0x40, pos+0x14] 内统计
    ai = 0
    anim_keys = sorted(anim_pos.keys())
    import bisect
    for pos in useful_pos:
        if pos - 0x80 < report_anchor:
            continue  # 已上报过该虚表
        lo, hi = pos - 0x40, pos + 0x14
        cnt = bisect.bisect_right(useful_pos, hi) - bisect.bisect_left(useful_pos, lo)
        if cnt >= 3:
            # 窗口内是否有动画区覆写
            anims = [(p, anim_pos[p]) for p in anim_keys if lo <= p <= hi]
            if anims:
                report_anchor = pos
                total += 1
                w(f"  CANDIDATE #{total} near {pos:#x} (seg {sname}): base-slot cnt={cnt}, anim overrides={len(anims)}")
                dump_lo = pos - 0x60
                for off in range(0, 0xA0, 4):
                    p = dump_lo + off
                    v = ida_bytes.get_dword(p)
                    tag = fname(v)
                    if tag:
                        tag = "func " + tag
                    elif ANIM_LO <= v < ANIM_HI:
                        tag = "*** ANIM ***"
                    mark = " <-- base" if v in useful else (" <-- anim" if ANIM_LO <= v < ANIM_HI else "")
                    w(f"    @ {p:#x}: {v:#010x} {tag}{mark}")
    seg = ida_segment.get_next_seg(seg.start_ea)
w(f"  total subclass candidates: {total}")

# 3) 延时派发入口
w("\n## 3. delayed dispatch entry sub_16EF690")
dec(0x16EF690)

# 4) 预算核算器 + 调用者
w("\n## 4. budget accountant sub_1E57CE0 + callers")
dec(0x1E57CE0, maxlines=800)
w("  --- xrefs to sub_1E57CE0 ---")
try:
    for xr in idautils.XrefsTo(0x1E57CE0):
        cf = ida_funcs.get_func(xr.frm)
        owner = f"{cf.start_ea:#x} ({ida_name.get_name(cf.start_ea)})" if cf else "no-func"
        w(f"    from {xr.frm:#x} in {owner}")
except Exception as e:
    w(f"    xref EXC {e}")

log.close()
idaapi.qexit(0)
