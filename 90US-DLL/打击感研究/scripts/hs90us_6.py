# -*- coding: utf-8 -*-
"""90US终末之光 hit stop 研究 R6：订阅注册函数 → 动画系统订阅者锁定
库: DFO_hitstop.i64 (主库只读副本)
输出: E:\\DOF LX\\90US终末之光-DLL\\打击感研究\\out\\hs90us_6.log
目标:
  1) sub_16EF1E0 全文（订阅注册头号候选：0x416D30C 的 6 处引用全在其中）
  2) sub_16EF1E0 全部调用者清单 → 各子系统订阅点（动画系统订阅者就在其中）
  3) sub_1AC81B0（另一 416D30C 用户）+ sub_35FB9B0（416D300 初始化器）
  4) map 内部：sub_D36AE0（按键查找）/ sub_2767D50 / sub_1C537C0（迭代器）
  5) 时间单位消费原语家族全文：sub_1E45300 / sub_1E48810 / sub_1E48950 / sub_1E45A40 / sub_1E57CE0 / sub_1E4ACE0
  6) 时间单位 getter 的写入者：sub_1E475B0 读 this+3864——扫 0xF18(3864) 立即数找写点（预算发放者）
"""
import idaapi, idautils, ida_hexrays, ida_funcs, ida_name, ida_bytes

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_6.log"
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
    for x in idautils.XrefsTo(ea):
        fn = ida_funcs.get_func(x.frm)
        owner = ida_name.get_name(fn.start_ea) if fn else "?"
        w(f"  {x.frm:#x} in {owner}")
        n += 1
    w(f"  total: {n}")

def scan_imm32(imm, label):
    w(f"\n### imm32 scan {imm:#x} ({label})")
    start, end = 0x401000, 0x3600000
    pat_str = " ".join(f"{b:02X}" for b in imm.to_bytes(4, "little"))
    patterns = ida_bytes.compiled_binpat_vec_t()
    ida_bytes.parse_binpat_str(patterns, start, pat_str, 16, 0)
    addr = start
    found = {}
    hits = 0
    while addr < end and addr != idaapi.BADADDR:
        res = ida_bytes.bin_search(addr, end, patterns, ida_bytes.BIN_SEARCH_FORWARD)
        if isinstance(res, tuple):
            addr = res[0]
        if addr == idaapi.BADADDR or addr >= end:
            break
        hits += 1
        f = ida_funcs.get_func(addr)
        if f:
            found.setdefault(f.start_ea, []).append(addr)
        addr += 1
    w(f"  raw hits: {hits}, unique functions: {len(found)}")
    for fea, lst in sorted(found.items()):
        w(f"  func {fea:#x} ({ida_name.get_name(fea)}): {len(lst)} hits at {[hex(a) for a in lst[:6]]}")

w("#" * 80)
w("# 90US hit stop R6: subscriber registration -> animation-system consumer lock")
w("#" * 80)

# 1) 订阅注册候选全文
w("\n## 1. subscriber registration candidate")
dec(0x16EF1E0)
xrefs(0x16EF1E0, "registration candidate sub_16EF1E0")

# 2) 其他 416D30C/416D300 用户
w("\n## 2. other register-global users")
dec(0x1AC81B0)
dec(0x35FB9B0)

# 3) map 内部
w("\n## 3. keyed-map internals")
dec(0xD36AE0)
dec(0x2767D50)
dec(0x1C537C0)

# 4) 时间单位消费原语家族
w("\n## 4. time-unit spend/query primitives")
for ea in [0x1E45300, 0x1E48810, 0x1E48950, 0x1E45A40, 0x1E57CE0, 0x1E4ACE0]:
    w(f"\n### primitive {ea:#x}")
    dec(ea)

# 5) 时间单位预算写入者扫描（this+3864 = 0xF18）
w("\n## 5. time-unit budget writer scan (offset 3864)")
scan_imm32(3864, "time-unit field this+3864")

log.close()
idaapi.qexit(0)
