# R20b: fix pseudocode iteration (use get_pseudocode/tag_remove) for sub_1C2A8F0 sink + key 71/72 consumers + xrefs
import idaapi, ida_hexrays, ida_lines, ida_funcs, idautils, idc

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_20b.log"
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
            for sl in cf.get_pseudocode():
                w("  " + ida_lines.tag_remove(sl.line))
                n += 1
                if n >= maxlines:
                    w("  ... (truncated at %d lines)" % maxlines)
                    break
    except Exception as e:
        w("  [Hexrays fail: %r]" % (e,))
    w("===== end 0x%x =====" % ea)

def callers(ea, label):
    w("--- callers of 0x%x (%s) ---" % (ea, label))
    n = 0
    for x in idautils.CodeRefsTo(ea, 0):
        fn = ida_funcs.get_func(x)
        fname = idc.get_func_name(x) if fn else "?"
        w("  0x%x in %s" % (x, fname))
        n += 1
    w("  total: %d" % n)

idaapi.auto_wait()
try:
    ida_hexrays.init_hexrays_plugin()
except Exception:
    pass

w("#" * 80)
w("# 90US hit stop R20b: sub_1C2A8F0 sink + key 71/72 consumers (fixed pseudocode iteration)")
w("#" * 80)

w("")
w("## 1. freeze-curve sink sub_1C2A8F0")
dec(0x1C2A8F0, 150)
w("")
callers(0x1C2A8F0, "freeze-curve sink")

w("")
w("## 2. class-101 key 71 consumer sub_1D33A00")
dec(0x1D33A00, 150)
w("")
callers(0x1D33A00, "key 71 consumer")

w("")
w("## 3. class-101 key 72 consumer sub_1D33BE0")
dec(0x1D33BE0, 150)
w("")
callers(0x1D33BE0, "key 72 consumer")

f.close()
qexit(0)
