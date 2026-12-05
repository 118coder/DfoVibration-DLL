# -*- coding: utf-8 -*-
"""90US终末之光 hit stop 研究 R15：工厂类分发表定位（场景冻结/击杀特写构造器）+ 击退档案结构
库: DFO_hitstop.i64 (主库只读副本)
输出: E:\\DOF LX\\90US终末之光-DLL\\打击感研究\\out\\hs90us_15.log
目标:
  1) 数据段扫描 dword 0x02052930（类 13 构造器）→ 工厂跳转表定位 → 类号→构造器全表映射
     （验证: 索引 13 对齐; 取 101=ATK hit-lag / 134=kill-cam / 174=伤害反馈 / 206=场景冻结 / 383 条目）
  2) 反编译类 206（场景冻结）与 134（击杀特写）构造器
  3) sub_1E83AC0（全局实体表枚举器）+ sub_1CC2360（工厂 switch 键提取器）定性
  4) sub_2BE1910（3064B 击退档案分配器）→ 档案内部结构
  5) 发散: 类表规模统计（修正"约 495 类"口径）
"""
import idaapi, idautils, ida_hexrays, ida_funcs, ida_name, ida_bytes, ida_segment, idc

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_15.log"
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

def find_dword_hits(value):
    """全数据段（非 .text）扫描指定 dword 值"""
    hits = []
    seg = ida_segment.get_first_seg()
    while seg:
        sname = ida_segment.get_segm_name(seg)
        if sname not in (".text", ".icode"):
            start, end = seg.start_ea, seg.end_ea
            pat = " ".join(f"{b:02X}" for b in value.to_bytes(4, "little"))
            patterns = ida_bytes.compiled_binpat_vec_t()
            ida_bytes.parse_binpat_str(patterns, start, pat, 16, 0)
            addr = start
            while addr < end and addr != idaapi.BADADDR:
                res = ida_bytes.bin_search(addr, end, patterns, ida_bytes.BIN_SEARCH_FORWARD)
                if isinstance(res, tuple):
                    addr = res[0]
                if addr == idaapi.BADADDR or addr >= end:
                    break
                hits.append((addr, sname))
                addr += 4
        seg = ida_segment.get_next_seg(seg.start_ea)
    return hits

w("#" * 80)
w("# 90US hit stop R15: factory class-dispatch table + scene-freeze/kill-cam ctors + knockback archive")
w("#" * 80)

# 1) 找类 13 构造器地址在数据段的出现
w("\n## 1. locate factory dispatch table via ctor of class 13 (0x2052930)")
hits = find_dword_hits(0x02052930)
w(f"  hits: {len(hits)}")
for a, sn in hits[:20]:
    w(f"    @ {a:#x} (seg {sn})")

# 对每个命中: 假设它是跳转表索引 13 的条目 → 表基址 = hit - 13*4
w("\n## 2. table hypothesis: base = hit - 13*4")
candidates = []
for a, sn in hits:
    base = a - 13 * 4
    ok = True
    for idx in (0, 1, 101, 134, 174, 206, 383):
        v = ida_bytes.get_dword(base + 4 * idx)
        if v != 0 and not is_func(v):
            ok = False
            break
    w(f"  base {base:#x}: alignment {'OK' if ok else 'FAIL'}")
    if ok:
        candidates.append(base)
w(f"  viable bases: {[hex(b) for b in candidates]}")

for base in candidates[:2]:
    w(f"\n  === dispatch table @ {base:#x} key entries ===")
    for idx in (0, 1, 12, 13, 14, 101, 134, 174, 206, 262, 383, 400, 450, 494):
        v = ida_bytes.get_dword(base + 4 * idx)
        nm = ida_name.get_name(v) if is_func(v) else "(not func)"
        w(f"    class {idx:4d}: {v:#010x} {nm}")
    # 表规模: 从基址向后数连续函数条目
    n = 0
    while True:
        v = ida_bytes.get_dword(base + 4 * n)
        if v == 0 or not is_func(v):
            break
        n += 1
        if n > 2000:
            break
    w(f"    contiguous func entries from base: {n}")

# 3) 类 206 / 134 构造器
w("\n## 3. scene-freeze (206) & kill-cam (134) constructors")
for base in candidates[:1]:
    for idx, label in ((206, "scene-freeze"), (134, "kill-cam"), (174, "damage-feedback")):
        v = ida_bytes.get_dword(base + 4 * idx)
        if is_func(v):
            w(f"\n  --- class {idx} ({label}) ctor {v:#x} ---")
            dec(v, maxlines=250)

# 4) 辅助函数
w("\n## 4. helpers")
w("  --- sub_1E83AC0 (global entity enumerator) ---")
dec(0x1E83AC0, maxlines=150)
w("  --- sub_1CC2360 (factory switch key extractor) ---")
dec(0x1CC2360, maxlines=150)
w("  --- sub_2BE1910 (knockback archive allocator) ---")
dec(0x2BE1910, maxlines=250)

log.close()
idaapi.qexit(0)
