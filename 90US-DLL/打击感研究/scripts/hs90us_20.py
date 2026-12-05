# R20: n3_2/n3_12 constant pool values + freeze-curve sink sub_1C2A8F0 + class-101 key 71/72 consumers
import idaapi, ida_hexrays, ida_bytes, ida_name, ida_lines, ida_funcs, idautils, idc, struct

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_20.log"
f = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    f.write(str(s) + "\n")

def dec(ea, maxlines=200):
    w("===== 0x%x decompile =====" % ea)
    try:
        cf = ida_hexrays.decompile(ea)
        if cf is None:
            w("  [decompile returned None]")
        else:
            n = 0
            for line in cf:
                w("  " + str(line))
                n += 1
                if n >= maxlines:
                    w("  ... (truncated at %d lines)" % maxlines)
                    break
    except Exception as e:
        w("  [Hexrays fail: %r]" % (e,))
    w("===== end 0x%x =====" % ea)

def disasm_scan(ea, pats):
    fcn = ida_funcs.get_func(ea)
    if not fcn:
        w("  no func at 0x%x" % ea)
        return
    cur = fcn.start_ea
    hits = 0
    while cur < fcn.end_ea:
        s = ida_lines.generate_disasm_line(cur, 0)
        if s:
            t = ida_lines.tag_remove(s)
            if any(p in t for p in pats):
                w("  0x%x: %s" % (cur, t))
                hits += 1
        cur = idc.next_head(cur, fcn.end_ea)
    w("  hits: %d" % hits)

idaapi.auto_wait()
try:
    ida_hexrays.init_hexrays_plugin()
except Exception:
    pass

w("#" * 80)
w("# 90US hit stop R20: n3_2/n3_12 constant values + sub_1C2A8F0 sink + key 71/72 consumers")
w("#" * 80)

w("")
w("## 1. named numeric constants (nXXX_XX pattern) in whole namelist")
import re
pat_re = re.compile(r"^n\d+(_\d+)?$")
found = []
for ea, name in idautils.Names():
    if pat_re.match(name):
        found.append((ea, name))
for ea, name in sorted(found):
    raw = ida_bytes.get_dword(ea)
    val = struct.unpack("<f", struct.pack("<I", raw))[0]
    raw64 = ida_bytes.get_qword(ea)
    val64 = struct.unpack("<d", struct.pack("<Q", raw64))[0]
    w("  %s @ 0x%x: dword 0x%08x = float %r | qword as double %r" % (name, ea, raw, val, val64))
w("  total named numeric constants: %d" % len(found))

w("")
w("## 2. direct lookup of specific names")
for nm in ["n3_2", "n3_12", "n2_5", "n2500", "flt_3654DD8"]:
    ea = ida_name.get_name_ea(idaapi.BADADDR, nm)
    if ea == idaapi.BADADDR:
        w("  %s: NOT FOUND as named item" % nm)
    else:
        raw = ida_bytes.get_dword(ea)
        val = struct.unpack("<f", struct.pack("<I", raw))[0]
        w("  %s @ 0x%x: raw 0x%08x = float %r" % (nm, ea, raw, val))

w("")
w("## 3. disasm scan: scene-freeze apply sub_1F86EC0 (constant refs)")
disasm_scan(0x1F86EC0, ["ds:", "n3_", "flt_", "0x3"])

w("")
w("## 4. disasm scan: kill-cam camera restore sub_1F6E1E0 tail (constant refs)")
disasm_scan(0x1F6E1E0, ["ds:", "n3_", "flt_3654DD8"])

w("")
w("## 5. freeze-curve sink sub_1C2A8F0")
dec(0x1C2A8F0, 120)

w("")
w("## 6. class-101 key 71 consumer sub_1D33A00")
dec(0x1D33A00, 120)

w("")
w("## 7. class-101 key 72 consumer sub_1D33BE0")
dec(0x1D33BE0, 120)

f.close()
qexit(0)
