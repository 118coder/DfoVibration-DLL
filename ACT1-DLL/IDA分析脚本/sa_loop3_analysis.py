# DfoVibration_OLD - sa_loop pass3: full enclosing func + helpers + score source + callers
import idaapi, idc, idautils, ida_funcs, ida_hexrays, ida_bytes, ida_name, os, traceback

OUT_PATH = os.environ.get("SA_LOOP_OUT3", None)
XREF_EA = 0x874BF0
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

def find_start_backward(ea, max_back=0x4000):
    cand = ida_bytes.prev_head(ea, 0x401000)
    guard = 0
    while cand >= ea - max_back and guard < 20000 and cand != idaapi.BADADDR:
        guard += 1
        b = ida_bytes.get_byte(cand)
        if b == 0x55:
            nb = ida_bytes.get_byte(cand + 1)
            if nb in (0x8B, 0x89, 0x81, 0x83, 0xEC, 0x57, 0x56, 0x53, 0xE8, 0x68, 0xFF):
                return cand
        elif b == 0x8B and ida_bytes.get_byte(cand + 1) == 0xFF and cand != ea:
            return cand
        cand = ida_bytes.prev_head(cand, 0x401000)
    return None

def refs_to_seg(sym, lo_ea, hi_ea, tag=None):
    """find direct references to addresses of the string symbol (push offset or data)"""
    out("== refs to %s in [0x%X, 0x%X] ==" % (sym, lo_ea, hi_ea))
    import ida_search
    n = 0
    ea = lo_ea
    while ea <= hi_ea - 4:
        v = ida_bytes.get_dword(ea)
        if v in (0xA84330, 0xA8433C, 0xA84350, 0xA84360, 0xA84368, 0xA843A4,
                 0xA844C4, 0xA844D4, 0xA844EC, 0xA84598, 0xA845A8, 0xA845B8,
                 0xA845CC, 0xA845DC):
            out("  %s at 0x%X -> 0x%X" % (tag or sym, ea, v))
            n += 1
            ea += 4
        else:
            ea = ida_bytes.next_head(ea, hi_ea)
    out("total=%d" % n)

def main():
    out("=== PASS3 ===")
    # 1) enclosing function
    st = find_start_backward(XREF_EA)
    out("backtrack candidate start=0x%X" % st)
    if st is None:
        # force start at the prologue-ish pattern: try a few candidates scanning back manually by bytes
        out("no prologue found; scanning bytes")
        for cand in range(XREF_EA - 0x1000, XREF_EA):
            if ida_bytes.get_byte(cand) == 0x55 and ida_bytes.get_byte(cand + 1) == 0x8B:
                out("  cand 0x%X: 55 8B" % cand)
        return
    if ida_funcs.get_func(st) is None:
        out("add_func(0x%X) -> %s" % (st, safe(ida_funcs.add_func, st)))
    f = ida_funcs.get_func(st)
    out("func 0x%X-0x%X name=%s" % (f.start_ea, f.end_ea, ida_name.get_name(f.start_ea)))
    out("")
    out("--- DECOMPILE (enclosing) ---")
    p = decomp(f.start_ea)
    out(p)
    out("")
    # loop/iteration hints in pseudocode
    for kw in ("for (", "while (", "->", " v", "count", "Count"):
        c = p.count(kw)
        if c:
            out("[pseudo] contains '%s' x%d" % (kw, c))

    # 2) writes to [esi+188h] (score float) + float ops inside function
    out("")
    out("== float/score ops in func 0x%X-0x%X ==" % (f.start_ea, f.end_ea))
    ea = f.start_ea
    guard = 0
    while ea < f.end_ea and guard < 50000:
        guard += 1
        mnem = idc.print_insn_mnem(ea)
        if mnem in ("fld", "fstp", "fadd", "fmul", "fsub", "fld1", "fldz", "fcom", "fcomp", "fcompp", "fild"):
            out("  0x%X: %s %s" % (ea, mnem, idc.print_operand(ea, 0)))
        ea = idc.next_head(ea, f.end_ea)
    # writes to [esi+188h]
    ea = f.start_ea
    guard = 0
    while ea < f.end_ea and guard < 50000:
        guard += 1
        d = idc.generate_disasm_line(ea, 0)
        if d and ("[esi+188h]" in d or "[esi+188H]" in d or "[esi+18Ch]" in d or "[esi+18cH]" in d or "[esi+190h]" in d or "[esi+190H]" in d):
            out("  ESC+188/18C/190 @ 0x%X: %s" % (ea, d))
        ea = idc.next_head(ea, f.end_ea)

    # 3) helpers
    for h in (0x433890, 0x873CD0):
        out("")
        out("=== HELPER 0x%X name=%s ===" % (h, ida_name.get_name(h)))
        hf = ida_funcs.get_func(h)
        if hf:
            out("range 0x%X-0x%X" % (hf.start_ea, hf.end_ea))
        out("--- decompile ---")
        out(decomp(h))
        out("--- callers (first 30) ---")
        n = 0
        for x in idautils.XrefsTo(h):
            f2 = ida_funcs.get_func(x.frm)
            nm = ida_name.get_name(f2.start_ea) if f2 else "(nofunc)"
            if n < 30:
                out("  <- 0x%X %s" % (x.frm, nm))
            n += 1
        out("callers total=%d" % n)

    # 4) caller chain of enclosing function
    out("")
    out("=== CALLERS of enclosing 0x%X ===" % f.start_ea)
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
    walk(f.start_ea, 1)

    # 5) global dword_BF1648 context
    out("")
    out("== dword_BF1648 usage (first 40) ==")
    n = 0
    for x in idautils.XrefsTo(0xBF1648):
        f2 = ida_funcs.get_func(x.frm)
        nm = ida_name.get_name(f2.start_ea) if f2 else "(nofunc)"
        if n < 40:
            out("  <- 0x%X func=%s | %s" % (x.frm, nm, safe(idc.generate_disasm_line, x.frm, 0)))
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