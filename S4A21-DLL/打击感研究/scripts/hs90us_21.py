# R21: exemption gates in diffusion/release executors + battle-layer hit-lag consumer + sub_22E8420 asm scan
import idaapi, ida_hexrays, ida_lines, ida_funcs, idautils, idc, re

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_21.log"
f = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    f.write(str(s) + "\n")

def dec(ea, maxlines=400):
    w("===== 0x%x decompile =====" % ea)
    try:
        cf = ida_hexrays.decompile(ea)
        if cf is None:
            w("  [decompile returned None]")
        else:
            n = 0
            for sl in cf.get_pseudocode():
                w("  " + ida_lines.tag_remove(sl.line))
                n += 1
                if n >= maxlines:
                    w("  ... (truncated at %d lines)" % maxlines)
                    break
    except Exception as e:
        w("  [Hexrays fail: %r]" % (e,))
    w("===== end 0x%x =====" % ea)

def asm_scan(ea, maxhits=400):
    fcn = ida_funcs.get_func(ea)
    if not fcn:
        w("  no func at 0x%x" % ea)
        return
    w("--- asm scan 0x%x - 0x%x (%d bytes): call/cmp/vt-offset lines ---" % (fcn.start_ea, fcn.end_ea, fcn.end_ea - fcn.start_ea))
    cur = fcn.start_ea
    hits = 0
    while cur < fcn.end_ea and hits < maxhits:
        s = ida_lines.generate_disasm_line(cur, 0)
        if s:
            t = ida_lines.tag_remove(s)
            if ("call" in t and "sub_" in t) or "cmp" in t or re.search(r"\+0x[0-9A-Fa-f]{2,4}\]", t):
                w("  0x%x: %s" % (cur, t))
                hits += 1
        cur = idc.next_head(cur, fcn.end_ea)
    w("  hits dumped: %d" % hits)

idaapi.auto_wait()
try:
    ida_hexrays.init_hexrays_plugin()
except Exception:
    pass

w("#" * 80)
w("# 90US hit stop R21: exemption gates + battle-layer consumer + sub_22E8420 asm")
w("#" * 80)

w("")
w("## 1. diffusion executor sub_8A5D30 (full - candidate filter / exemption gates)")
dec(0x8A5D30, 400)

w("")
w("## 2. global release sub_8A3F40 (full - walk & type gates)")
dec(0x8A3F40, 400)

w("")
w("## 3. tier/kind getter sub_2AC96A0 (used by class 101 flash / class 174 damage-number gates)")
dec(0x2AC96A0, 120)

w("")
w("## 4. battle-layer hit-lag consumer sub_1CCF590 (attack-speed coupling site)")
dec(0x1CCF590, 400)

w("")
w("## 5. sub_22E8420 asm-level scan (R13 Hexrays-fail backlog)")
asm_scan(0x22E8420, 400)

f.close()
qexit(0)
