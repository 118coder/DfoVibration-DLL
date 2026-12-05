# -*- coding: utf-8 -*-
"""90US终末之光 hit stop 研究 R13：受击硬直（通道7/键13）施加与解除全链 + 场景冻结触发器
库: DFO_hitstop.i64 (主库只读副本)
输出: E:\\DOF LX\\90US终末之光-DLL\\打击感研究\\out\\hs90us_13.log
目标:
  1) sub_2052930（效应类 13 = 受击硬直实现体, 468B）全文 → 施加现场（通道 7/键 13 写入）与解除逻辑
  2) sub_2280E40（清除样本, 模式 4）全文 → 解除路径
  3) 两者的 xrefs → 调用者清单 → 前 6 个调用者全文（战斗层施加点）
  4) 发散: 场景冻结（效应类 206）构造点——scan_imm32(0xCE) 过滤含 sub_10B0350 调用的函数 → 慢动作/全场冻结触发器
"""
import idaapi, idautils, ida_hexrays, ida_funcs, ida_name, ida_bytes

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_13.log"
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

def xrefs(ea, label):
    w(f"\n  --- xrefs to {ea:#x} ({label}) ---")
    n = 0
    try:
        for xr in idautils.XrefsTo(ea):
            cf = ida_funcs.get_func(xr.frm)
            owner = f"{cf.start_ea:#x} ({ida_name.get_name(cf.start_ea)})" if cf else "no-func"
            w(f"    from {xr.frm:#x} in {owner}")
            n += 1
    except Exception as e:
        w(f"    EXC {e}")
    w(f"    total: {n}")
    return n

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

w("#" * 80)
w("# 90US hit stop R13: hit-stagger (ch7/key13) apply/release chain + scene-freeze triggers")
w("#" * 80)

# 1) 类 13 受击硬直实现体
w("\n## 1. effect class 13 hit-stagger body sub_2052930")
dec(0x2052930)

# 2) 清除样本
w("\n## 2. clear sample sub_2280E40")
dec(0x2280E40)

# 3) 调用者
w("\n## 3. callers")
x1 = xrefs(0x2052930, "class-13 body")
callers1 = set()
try:
    for xr in idautils.XrefsTo(0x2052930):
        f = ida_funcs.get_func(xr.frm)
        if f:
            callers1.add(f.start_ea)
except Exception:
    pass
for fea in sorted(callers1)[:6]:
    w(f"\n  === class-13 caller {fea:#x} ===")
    dec(fea, maxlines=400)

x2 = xrefs(0x2280E40, "clear sample")
callers2 = set()
try:
    for xr in idautils.XrefsTo(0x2280E40):
        f = ida_funcs.get_func(xr.frm)
        if f:
            callers2.add(f.start_ea)
except Exception:
    pass
for fea in sorted(callers2)[:4]:
    w(f"\n  === clear-sample caller {fea:#x} ===")
    dec(fea, maxlines=300)

# 4) 发散: 场景冻结类 206 构造点
w("\n## 4. divergent: scene-freeze (class 206) construction sites")
f206 = scan_imm32(206, "class 206 / misc")
cand = []
for fea, lst in f206.items():
    try:
        cf = ida_hexrays.decompile(fea)
        if cf is None:
            continue
        s = str(cf)
        if "sub_10B0350" in s and ("206" in s or "0xCE" in s or "0xce" in s):
            cand.append(fea)
            w(f"  SCENE-FREEZE CANDIDATE: {fea:#x} ({ida_name.get_name(fea)})")
    except Exception:
        pass
w(f"  total: {len(cand)}")
for fea in cand[:4]:
    w(f"\n  === scene-freeze candidate {fea:#x} ===")
    dec(fea, maxlines=400)

log.close()
idaapi.qexit(0)
