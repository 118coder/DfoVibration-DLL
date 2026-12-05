# -*- coding: utf-8 -*-
"""90US终末之光 hit stop 研究 R16：类 206（场景冻结）/134（击杀特写）构造器汇编级定位
库: DFO_hitstop.i64 (主库只读副本)
输出: E:\\DOF LX\\90US终末之光-DLL\\打击感研究\\out\\hs90us_16.log
方法:
  1) 工厂 sub_10B0350 函数边界内逐指令反汇编（R14 教训: ida_lines/idc, 不用 ida_ua）
     过滤含 "0CEh"/"086h" 的比较指令 → 类号比较点
  2) 每个命中点 dump ±0x30 指令上下文 → 分支目标里的构造器 call
  3) 定位到的构造器 → 反编译 + vtable dump
"""
import idaapi, idautils, ida_hexrays, ida_funcs, ida_name, ida_bytes, ida_lines

OUT = r"E:\DOF LX\\90US终末之光-DLL\\打击感研究\\out\\hs90us_16.log"
OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_16.log"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")

def disasm(ea):
    try:
        s = ida_lines.generate_disasm_line(ea, 0)
        if s:
            return ida_lines.tag_remove(s)
    except Exception:
        pass
    try:
        import idc
        return idc.GetDisasm(ea) or ""
    except Exception:
        return ""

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
w("# 90US hit stop R16: asm-level localization of class 206/134 constructors in factory")
w("#" * 80)

FACTORY = 0x10B0350
f = ida_funcs.get_func(FACTORY)
if not f:
    w("  factory func not found!")
    log.close()
    idaapi.qexit(0)
fstart, fend = f.start_ea, f.end_ea
w(f"factory bounds: {fstart:#x} - {fend:#x} ({fend-fstart} bytes)")

# 逐指令过滤类号比较
w("\n## 1. class-number comparison points (0CEh=206, 086h=134, 0Dh=13)")
hits_206, hits_134, hits_13 = [], [], []
ea = fstart
while ea < fend:
    line = disasm(ea)
    if line:
        if "0CEh" in line:
            hits_206.append(ea)
        if "086h" in line:
            hits_134.append(ea)
        if "0Dh" in line and ("cmp" in line or "sub" in line):
            hits_13.append(ea)
    nxt = ida_bytes.next_head(ea, fend)
    if nxt <= ea:
        break
    ea = nxt
w(f"  0CEh lines: {len(hits_206)} at {[hex(x) for x in hits_206[:20]]}")
w(f"  086h lines: {len(hits_134)} at {[hex(x) for x in hits_134[:20]]}")
w(f"  0Dh cmp lines: {len(hits_13)} at {[hex(x) for x in hits_13[:20]]}")

def dump_context(anchor, before=0x30, after=0x30):
    w(f"  --- context around {anchor:#x} ---")
    # 收集范围内的指令头
    heads = []
    ea = anchor - before
    while ea < anchor + after:
        h = ida_bytes.next_head(ea, anchor + after)
        if h == idaapi.BADADDR or h <= ea:
            ea += 1
            continue
        heads.append(h)
        ea = h
    for h in heads:
        mark = " <<<" if h == anchor else ""
        w(f"    {h:#x}: {disasm(h)}{mark}")

w("\n## 2. contexts")
for a in hits_206[:6]:
    dump_context(a)
for a in hits_134[:4]:
    dump_context(a)
for a in hits_13[:3]:
    dump_context(a)

# 3) 从上下文中提取 call 目标并反编译（类 206 优先）
w("\n## 3. extract ctor targets near 0CEh comparisons")
ctor_cands = set()
for a in hits_206:
    ea = a
    for _ in range(12):
        ea = ida_bytes.next_head(ea, fend)
        if ea == idaapi.BADADDR:
            break
        line = disasm(ea)
        if line.startswith("call"):
            # 提取目标
            for tok in line.replace(",", " ").split():
                if tok.startswith("sub_") or tok.startswith("loc_"):
                    try:
                        addr = int(tok[4:], 16)
                        ctor_cands.add((addr, a))
                    except ValueError:
                        pass
                elif tok.startswith("0x"):
                    pass
            break
for addr, near in sorted(ctor_cands):
    w(f"  ctor candidate {addr:#x} (near cmp at {near:#x}): {'func' if is_func(addr) else 'not-func'}")
for addr, _ in sorted(ctor_cands)[:4]:
    if is_func(addr):
        w(f"\n  === ctor candidate {addr:#x} ===")
        dec(addr, maxlines=250)

log.close()
idaapi.qexit(0)
