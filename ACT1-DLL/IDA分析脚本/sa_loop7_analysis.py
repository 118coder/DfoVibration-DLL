# DfoVibration_OLD - sa_loop pass7: score fill function sub_873DF0
import idaapi, idc, idautils, ida_funcs, ida_hexrays, ida_bytes, ida_name, os, traceback

OUT_PATH = os.environ.get("SA_LOOP_OUT7", None)
lines = []

def out(s=""):
    lines.append(str(s))

def safe(fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception as e:
        return "<ERR %r>" % e

def decomp(ea):
    try:
        c = ida_hexrays.decompile(ea)
        return str(c) if c else "<None>"
    except Exception as e:
        return "<DECOMPILE ERR %r>" % e

def main():
    out("=== PASS7 : sub_873DF0 (score-data fill) ===")
    out("range=%s" % safe(lambda: "%X-%X" % (ida_funcs.get_func(0x873DF0).start_ea, ida_funcs.get_func(0x873DF0).end_ea)))
    out("--- decompile ---")
    p = decomp(0x873DF0)
    out(p)
    out("--- callers ---")
    for x in idautils.XrefsTo(0x873DF0):
        f2 = ida_funcs.get_func(x.frm)
        nm = ida_name.get_name(f2.start_ea) if f2 else "(nofunc)"
        out("  <- 0x%X kind=%d %s | %s" % (x.frm, x.type, nm, safe(idc.generate_disasm_line, x.frm, 0)))
    out("")
    out("=== sub_871A50 (case0 helper candidate) ===")
    out("range=%s" % safe(lambda: "%X-%X" % (ida_funcs.get_func(0x871A50).start_ea, ida_funcs.get_func(0x871A50).end_ea)))
    out("--- decompile ---")
    out(decomp(0x871A50))
    out("--- callers (first 15) ---")
    n = 0
    for x in idautils.XrefsTo(0x871A50):
        f2 = ida_funcs.get_func(x.frm)
        nm = ida_name.get_name(f2.start_ea) if f2 else "(nofunc)"
        if n < 15:
            out("  <- 0x%X %s" % (x.frm, nm))
        n += 1
    out("total=%d" % n)
    out("")
    out("=== DONE ===")

try:
    main()
except Exception as e:
    out("EXCEPTION: %r" % e)
    out(traceback.format_exc())

data = "\n".join(lines)
if OUT_PATH:
    with open(OUT_PATH, "w", encoding="utf-8", errors="replace") as fh:
        fh.write(data)
else:
    print(data)
idc.qexit(0)