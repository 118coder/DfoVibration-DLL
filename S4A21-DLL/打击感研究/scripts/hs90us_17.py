# -*- coding: utf-8 -*-
"""90US终末之光 hit stop 研究 R17：工厂 jumptable case 块定位（类 13/101/134/174/206/383 构造器）
库: DFO_hitstop.i64 (主库只读副本)
输出: E:\\DOF LX\\90US终末之光-DLL\\打击感研究\\out\\hs90us_17.log
方法:
  1) 工厂 sub_10B0350 (0x10B0350-0x10B55A9) 逐指令反汇编, 收集 "jumptable 010B0394 case N" 注释
  2) 目标 case: 13(受击硬直, 验证=sub_2052930), 101(ATK hit-lag), 134(kill-cam), 174(伤害反馈), 206(场景冻结), 383(hit-lag 载体)
  3) 每个 case 块 dump 后续 12 条指令 → 提取 push 大小 / 状态字节 / 构造器 call
  4) 构造器反编译 + vtable 提取（*this = &off_XXX）→ 关键槽反编译
"""
import idaapi, idautils, ida_hexrays, ida_funcs, ida_name, ida_bytes, ida_lines
import re

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_17.log"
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
    return ""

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

def is_func(ea):
    f = ida_funcs.get_func(ea)
    return f is not None and f.start_ea == ea

w("#" * 80)
w("# 90US hit stop R17: factory jumptable case blocks -> ctors of classes 13/101/134/174/206/383")
w("#" * 80)

FSTART, FEND = 0x10B0350, 0x10B55A9
TARGET_CASES = {13: "hit-stagger", 101: "ATK hit-lag", 134: "kill-cam",
                174: "damage-feedback", 206: "scene-freeze", 383: "hit-lag carrier"}

# 1) 收集所有 case 块
w("\n## 1. collect jumptable case blocks")
case_blocks = {}  # case_no -> block start ea
ea = FSTART
all_lines = []
while ea < FEND:
    line = disasm(ea)
    if line:
        all_lines.append((ea, line))
        m = re.search(r"jumptable 010B0394 case (\d+)", line)
        if m:
            n = int(m.group(1))
            case_blocks.setdefault(n, ea)
    nxt = ida_bytes.next_head(ea, FEND)
    if nxt <= ea:
        break
    ea = nxt
w(f"  total case blocks: {len(case_blocks)} (range {min(case_blocks) if case_blocks else '-'}..{max(case_blocks) if case_blocks else '-'})")

# 2) 目标 case 块 dump
w("\n## 2. target case blocks")
line_index = {ea: i for i, (ea, _) in enumerate(all_lines)}
for n, label in sorted(TARGET_CASES.items()):
    if n not in case_blocks:
        w(f"  case {n} ({label}): NOT FOUND")
        continue
    bea = case_blocks[n]
    w(f"\n  --- case {n} ({label}) @ {bea:#x} ---")
    i = line_index.get(bea, 0)
    for ea2, line in all_lines[i:i+14]:
        w(f"    {ea2:#x}: {line}")

# 3) 提取每个目标 case 的构造器
w("\n## 3. ctor extraction")
import re as _re
ctors = {}
for n, label in sorted(TARGET_CASES.items()):
    if n not in case_blocks:
        continue
    bea = case_blocks[n]
    i = line_index.get(bea, 0)
    size = tag = None
    ctor = None
    for ea2, line in all_lines[i:i+16]:
        m = _re.search(r"push\s+([0-9A-F]+)h", line)
        if m and size is None and "jumptable" in line:
            size = int(m.group(1), 16)
        m = _re.search(r"mov\s+byte ptr \[ebp\+var_4\], ([0-9A-F]+)h", line)
        if m and tag is None:
            tag = int(m.group(1), 16)
        m = _re.search(r"call\s+(?:sub|loc)_([0-9A-F]+)", line)
        if m:
            addr = int(m.group(1), 16)
            if addr not in (0x2C72360,):
                ctor = addr
                break
    ctors[n] = (ctor, size, tag)
    w(f"  case {n} ({label}): ctor={hex(ctor) if ctor else None} size={hex(size) if size else None} tag={hex(tag) if tag is not None else None} {'FUNC' if ctor and is_func(ctor) else ''}")

# 4) 构造器反编译
w("\n## 4. ctor decompiles")
for n, (ctor, size, tag) in sorted(ctors.items()):
    if ctor and is_func(ctor):
        w(f"\n  === class {n} ctor {ctor:#x} (size {hex(size) if size else '?'}, tag {hex(tag) if tag is not None else '?'}) ===")
        dec(ctor, maxlines=200)

log.close()
idaapi.qexit(0)
