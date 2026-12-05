# R24: full body of the two calculator cores (recipient calculator + formula) -> variant parameter table source
import idaapi, ida_hexrays, ida_lines

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_24.log"
f = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    f.write(str(s) + "\n")

def dec(ea, maxlines=300):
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

idaapi.auto_wait()
try:
    ida_hexrays.init_hexrays_plugin()
except Exception:
    pass

w("#" * 80)
w("# 90US hit stop R24: recipient calculator sub_1E50550 + formula sub_1E576C0 full bodies (variant param table)")
w("#" * 80)

w("")
w("## 1. recipient calculator sub_1E50550 (full)")
dec(0x1E50550, 300)

w("")
w("## 2. formula core sub_1E576C0 (full)")
dec(0x1E576C0, 300)

f.close()
qexit(0)
