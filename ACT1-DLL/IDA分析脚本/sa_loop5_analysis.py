# DfoVibration_OLD - sa_loop pass5: vtable evidence + window class + score-read sites + consts
import idaapi, idc, idautils, ida_funcs, ida_hexrays, ida_bytes, ida_name, ida_segment, os, traceback
import struct

OUT_PATH = os.environ.get("SA_LOOP_OUT5", None)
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

def disasm_range(lo, hi, max_items=2000):
    ea = lo
    guard = 0
    while ea <= hi and guard < max_items:
        guard += 1
        out("  0x%X: %s" % (ea, safe(idc.generate_disasm_line, ea, 0)))
        nx = idc.next_head(ea, hi + 1)
        if nx == ea or nx == idaapi.BADADDR:
            break
        ea = nx

def main():
    out("=== PASS5 ===")
    MERGED = 0x874960

    # 1) vtable evidence: dword == 0x874960 anywhere in data
    out("== dword refs to 0x874960 (vtable slots / indirect call tables) ==")
    n = 0
    for seg in idautils.Segments():
        s = ida_segment.getseg(seg)
        ea = s.start_ea
        while ea <= s.end_ea - 4:
            v = ida_bytes.get_dword(ea)
            if v == 0x874960:
                out("  dword@0x%X (seg %s) -> 0x874960" % (ea, ida_segment.get_segm_name(s)))
                n += 1
            ea += 4
    out("total=%d" % n)

    # 2) window class sub_89D0D0 (calls sub_873CD0 at 0x89D1A6)
    out("")
    out("=== sub_89D0D0 ===")
    out("range=%s" % safe(lambda: "%X-%X" % (ida_funcs.get_func(0x89D0D0).start_ea, ida_funcs.get_func(0x89D0D0).end_ea)))
    out("--- decompile ---")
    out(decomp(0x89D0D0))
    out("--- callers (up to 2 levels) ---")
    seen = set()
    def walk(ea, depth):
        if depth > 3 or ea in seen:
            return
        seen.add(ea)
        f2 = ida_funcs.get_func(ea)
        out("L%d func 0x%X %s (%X-%X)" % (depth, ea, ida_name.get_name(ea),
            f2.start_ea if f2 else 0, f2.end_ea if f2 else 0))
        for x in idautils.XrefsTo(ea):
            f3 = ida_funcs.get_func(x.frm)
            nm = ida_name.get_name(f3.start_ea) if f3 else "(nofunc)"
            out("    <- 0x%X kind=%d func=%s | %s" % (x.frm, x.type, nm, safe(idc.generate_disasm_line, x.frm, 0)))
            if f3 and x.type in (idc.fl_CN, idc.fl_CF, idc.fl_JF, idc.fl_JN):
                walk(f3.start_ea, depth + 1)
    walk(0x89D0D0, 1)

    # 3) score-read sites: disasm of count-up float regions
    for tag, lo, hi in (("state0 score float block", 0x874A00, 0x874A60),
                        ("state4-6 rank/score block A", 0x874D80, 0x874DF0),
                        ("state>=7 score block B", 0x875010, 0x875060),
                        ("score add progress", 0x875260, 0x8752B0),
                        ("score display ftol", 0x874B90, 0x874BC0)):
        out("")
        out("== %s [0x%X,0x%X] ==" % (tag, lo, hi))
        disasm_range(lo, hi)

    # 4) state dispatch map 0x874C12-0x874E80
    out("")
    out("== state dispatch 0x874C12-0x874E80 ==")
    disasm_range(0x874C12, 0x874E80)

    # 5) float constants values
    out("")
    out("== float constants ==")
    for fl in (0xA83C08, 0xA844C0, 0xA844E4, 0xA844E8, 0x9998A0, 0x9998B4, 0x99A6A0, 0x99A6B4):
        b = ida_bytes.get_bytes(fl, 4)
        v = struct.unpack("<f", b)[0] if b else None
        out("  flt_%X = %r (bytes %s)" % (fl, v, b.hex() if b else ""))

    # 6) writers of dword_BF1648 / dword_D1859C (identity)
    for g, gn in ((0xBF1648, "dword_BF1648"), (0xD1859C, "dword_D1859C")):
        out("")
        out("== writers of %s ==" % gn)
        n = 0
        for x in idautils.XrefsTo(g):
            f2 = ida_funcs.get_func(x.frm)
            nm = ida_name.get_name(f2.start_ea) if f2 else "(nofunc)"
            d = safe(idc.generate_disasm_line, x.frm, 0)
            if d and ("mov" in d) and ("ds:" in d):
                out("  <- 0x%X %s | %s" % (x.frm, nm, d))
                n += 1
        out("writers total=%d" % n)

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