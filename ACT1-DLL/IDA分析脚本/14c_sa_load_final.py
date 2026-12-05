# DfoVibration_OLD - SA-LOAD pass3 (final evidence): full '.dll' string list + decompile
# the two unnamed LoadLibrary callers 0x8F8E00 / 0x8F9150 + registry funcs for completeness.
# usage: idat.exe -A -S"<this script>" -L<log> <copy.i64>
import idaapi, idc, idautils, ida_nalt, ida_segment, ida_bytes, ida_hexrays, ida_ida, ida_funcs, ida_name
import os, traceback, struct

OUT = os.environ.get("SA_LOAD3_OUT", r"E:\LX\DfoVibration_OLD\数据分析结果\sa_load3_result.txt")
lines = []

def out(s=""):
    lines.append(str(s))

def flush():
    try:
        with open(OUT, "w", encoding="utf-8", errors="replace") as f:
            f.write("\n".join(lines))
    except Exception:
        pass

def safe(fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception as e:
        return "<ERR %r>" % e

def isexec(ea):
    seg = ida_segment.getseg(ea)
    return bool(seg) and bool(seg.perm & 1)

def fname(ea):
    return idc.get_func_name(ea) or "?"

def dump_func(ea, label, nlines=60):
    fn = ida_funcs.get_func(ea)
    fsz = fn.size() if fn else 0
    out("")
    out("--- %s @0x%X %s (size=0x%X) ---" % (label, ea, fname(ea), fsz))
    try:
        cf = ida_hexrays.decompile(ea)
        tl = str(cf).split("\n")
        out("\n".join(tl[:nlines]))
        if len(tl) > nlines:
            out("... (%d more lines)" % (len(tl) - nlines))
    except Exception as e:
        out("decompile failed: %r" % e)
    flush()

def main():
    out("=== 1. FULL '.dll' STRING LIST (all 95, with exec xref funcs) ===")
    for s in idautils.Strings():
        ea = s.ea
        try:
            ss = str(s)
            if isinstance(ss, bytes):
                ss = ss.decode("latin1", "replace")
        except Exception:
            continue
        if ".dll" not in ss.lower():
            continue
        ex = []
        for x in idautils.XrefsTo(ea):
            if isexec(x.frm):
                ex.append("0x%X %s" % (x.frm, fname(x.frm)))
        out("  str@0x%X '%s'  execXrefs=%d %s" % (ea, ss[:90], len(ex), ", ".join(ex[:3])))
    flush()

    out("")
    out("=== 2. LoadLibrary callers 0x8F8E00 / 0x8F9150 ===")
    dump_func(0x8F8E00, "loader sub_8F8E00", 60)
    dump_func(0x8F9150, "loader sub_8F9150", 60)
    dump_func(0x8BCA10, "registry sub_8BCA10", 40)
    dump_func(0x8F9300, "registry sub_8F9300", 40)
    dump_func(0x8CCC70, "npk-scan sub_8CCC70 (*.npk)", 40)

    out("")
    out("=== DONE ===")

try:
    main()
except Exception as e:
    out("EXCEPTION: %r" % e)
    out(traceback.format_exc())

data = "\n".join(lines)
try:
    with open(OUT, "w", encoding="utf-8", errors="replace") as f:
        f.write(data)
except Exception as e:
    print("cannot write %s: %r" % (OUT, e))
    print(data)
idc.qexit(0)