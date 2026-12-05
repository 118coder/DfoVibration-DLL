# -*- coding: utf-8 -*-
"""90US终末之光 hit stop 研究 R7：订阅者基类 → 帧冻结执行者锁定
库: DFO_hitstop.i64 (主库只读副本)
输出: E:\\DOF LX\\90US终末之光-DLL\\打击感研究\\out\\hs90us_7.log
目标:
  1) sub_2C6E470（订阅者基类构造）全文 → 基类 vtable
  2) sub_16EF7B0（分发器每帧/收尾处理——槽计时器延时派发现场）
  3) sub_16EE7C0（关停族）
  4) 0x1ADE61F（分发器构造点）所在函数定性
  5) .rdata 虚表扫描：slot+4（第 2 槽）落在动画区 0x89C000-0x8AD000 的虚表 = 帧冻结执行者候选
  6) 发散：sub_2C7FA10 帧率调节器全文（60 帧锁在哪、Sleep 预算算法）
"""
import idaapi, idautils, ida_hexrays, ida_funcs, ida_name, ida_bytes, ida_segment

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_7.log"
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

w("#" * 80)
w("# 90US hit stop R7: subscriber base class -> frame-freeze executor lock")
w("#" * 80)

# 1) 订阅者基类构造
w("\n## 1. subscriber base constructor")
dec(0x2C6E470)

# 2) 分发器每帧/收尾处理器
w("\n## 2. dispatcher per-frame/shutdown handler")
dec(0x16EF7B0)
dec(0x16EE7C0)

# 3) 构造点所在函数
w("\n## 3. dispatcher construction site owner")
f = ida_funcs.get_func(0x1ADE61F)
if f:
    w(f"  0x1ADE61F in func {f.start_ea:#x} ({ida_name.get_name(f.start_ea)})")
    dec(f.start_ea, maxlines=2000)
else:
    w("  0x1ADE61F not in any function — scanning backwards for function head")
    ea = 0x1ADE61F
    while ea > 0x1ADE61F - 0x4000:
        if is_func(ea):
            w(f"  nearest head: {ea:#x} ({ida_name.get_name(ea)})")
            dec(ea, maxlines=2000)
            break
        ea -= 4

# 4) .rdata 虚表扫描：slot+4 落在动画区
w("\n## 4. vtable scan: vt+4 slot in animation region 0x89C000-0x8AD000")
anim_lo, anim_hi = 0x89C000, 0x8AD000
seg = ida_segment.get_first_seg()
count = 0
while seg:
    # 只扫数据段（非 .text）：起始探测
    ea = seg.start_ea
    end = seg.end_ea
    # 逐 dword 找指向动画区的指针，且前一个 dword 也是函数指针（虚表形态）
    cur = ea
    while cur < end - 8:
        v = ida_bytes.get_dword(cur)
        if anim_lo <= v < anim_hi and is_func(v):
            prev = ida_bytes.get_dword(cur - 4)
            if is_func(prev):
                # dump 该虚表前后各 8 槽
                w(f"  candidate vtable near {cur - 4:#x}: slot0={prev:#x} slot1={v:#x}")
                base = cur - 4 - 8 * 4
                for i in range(20):
                    vv = ida_bytes.get_dword(base + 4 * i)
                    tag = ""
                    if is_func(vv):
                        tag = f"func {ida_name.get_name(vv)}"
                    elif anim_lo <= vv < anim_hi:
                        tag = "ANIM"
                    w(f"    +{4*i:#06x} @ {base + 4*i:#x}: {vv:#010x} {tag}")
                count += 1
                if count > 60:
                    break
        cur += 4
    if count > 60:
        break
    seg = ida_segment.get_next_segment(seg.start_ea)
w(f"  total candidates: {count}")

# 5) 发散：帧率调节器
w("\n## 5. frame-rate governor (divergent: 60fps lock)")
dec(0x2C7FA10)

log.close()
idaapi.qexit(0)
