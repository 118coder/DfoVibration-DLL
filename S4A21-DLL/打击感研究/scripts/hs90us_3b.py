# -*- coding: utf-8 -*-
"""90US终末之光 hit stop 研究 R3b：R3 补跑——霸体/连击字节扫描 + stat 查询
（R3 前三节已成功输出至 hs90us_3.log；本脚本只补第 4/5/6 节，修正 IDA 9.4 bin_search API）
库: DFO_hitstop.i64
输出: E:\\DOF LX\\90US终末之光-DLL\\打击感研究\\out\\hs90us_3b.log
"""
import idaapi, idautils, ida_hexrays, ida_funcs, ida_name, ida_bytes

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_3b.log"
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
    """IDA 9.4 兼容版：parse_binpat_str + bin_search(patterns, flags)"""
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
        w(f"  func {fea:#x} ({ida_name.get_name(fea)}): {len(lst)} hits at {[hex(a) for a in lst[:8]]}")
    return found

w("#" * 80)
w("# 90US hit stop R3b: super armor + combo counter byte scans + stat query")
w("#" * 80)

w("\n## 4. super armor offset 32660 + hit-state query")
scan_imm32(32660, "super armor absorb counter this+32660")
dec(0x1D33370)

w("\n## 5. combo counter offset 25860")
scan_imm32(25860, "combo counter this+25860")

w("\n## 6. stat query sub_1ABFA90")
dec(0x1ABFA90)
xrefs(0x1ABFA90, "stat query")

log.close()
idaapi.qexit(0)
