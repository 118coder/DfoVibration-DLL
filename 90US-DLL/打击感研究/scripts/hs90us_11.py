# -*- coding: utf-8 -*-
"""90US终末之光 hit stop 研究 R11：785/786 的战斗层写入点（最后一环）
库: DFO_hitstop.i64 (主库只读副本)
输出: E:\\DOF LX\\90US终末之光-DLL\\打击感研究\\out\\hs90us_11.log
目标:
  1) scan_imm32(785) / scan_imm32(786) 全 .text 字节扫描
  2) 按区域过滤候选（战斗 0x19F0000-0x1D33000 / 动画 0x89C000-0x8AD000 / 演出 0x16E0000-0x16F0000 / 分发 0x16EF000-0x16F0000）
  3) 反编译候选（上限 40），文本含 785/786 的完整 dump 前 12 个
  4) sub_16E7CD0 定性（sub_8A2E00 收尾的 nkpi 信号调用）
"""
import idaapi, idautils, ida_hexrays, ida_funcs, ida_name, ida_bytes

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_11.log"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")

def dec(ea, maxlines=400000):
    try:
        f = ida_funcs.get_func(ea)
        if not f:
            w(f"  [{ea:#x}] no func")
            return ""
        cf = ida_hexrays.decompile(f)
        if cf is None:
            w(f"  [{ea:#x}] decompile failed")
            return ""
        s = str(cf)
        lines = s.splitlines()
        w(f"===== {ea:#x} ({ida_name.get_name(ea)}) decompile ({len(lines)} lines) =====")
        for l in lines[:maxlines]:
            w(l)
        w(f"===== end {ea:#x} =====")
        return s
    except Exception as e:
        w(f"  [{ea:#x}] EXC {e}")
        return ""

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
    return found

REGIONS = ((0x89C000, 0x8AD000, "anim"), (0x16E0000, 0x16F0000, "fx"),
           (0x19F0000, 0x1D33000, "combat"), (0x16EF000, 0x16F0000, "dispatch"))

def region_of(fea):
    for lo, hi, name in REGIONS:
        if lo <= fea < hi:
            return name
    return None

w("#" * 80)
w("# 90US hit stop R11: who writes event 785/786 into entity registers")
w("#" * 80)

f785 = scan_imm32(785, "event key 785")
f786 = scan_imm32(786, "event key 786")

w("\n## 1. region-filtered candidates")
cands = []
for fea, lst in sorted(f785.items()):
    r = region_of(fea)
    if r:
        cands.append((fea, 785, len(lst), r))
for fea, lst in sorted(f786.items()):
    r = region_of(fea)
    if r and fea not in f785:
        cands.append((fea, 786, len(lst), r))
cands.sort(key=lambda t: (-t[2], t[0]))
for fea, key, n, r in cands:
    w(f"  {fea:#x} ({ida_name.get_name(fea)}) key~{key} hits={n} region={r}")
w(f"  total region candidates: {len(cands)}")

w("\n## 2. decompile + verify candidates (text must mention 785/786)")
verified = []
for fea, key, n, r in cands[:40]:
    try:
        cf = ida_hexrays.decompile(fea)
        if cf is None:
            continue
        s = str(cf)
        if " 785" in s or "(785" in s or "== 785" in s or " 786" in s or "(786" in s or "== 786" in s:
            verified.append((fea, r))
            w(f"  VERIFIED: {fea:#x} ({ida_name.get_name(fea)}) region={r}")
    except Exception:
        pass
w(f"  verified: {len(verified)}")

w("\n## 3. full dump of first 12 verified")
for fea, r in verified[:12]:
    w(f"\n  === {fea:#x} ({r}) ===")
    dec(fea, maxlines=400)

w("\n## 4. sub_16E7CD0 (nkpi signal at end of sub_8A2E00)")
dec(0x16E7CD0, maxlines=200)

log.close()
idaapi.qexit(0)
