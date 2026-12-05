# DfoVibration_OLD - sa_loop pass2: enclosing func + state table + helper ident + callers
import idaapi, idc, idautils, ida_funcs, ida_hexrays, ida_bytes, ida_name, os, traceback

OUT_PATH = os.environ.get("SA_LOOP_OUT2", None)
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

def disasm_range(lo, hi):
    ea = lo
    guard = 0
    while ea <= hi and guard < 4000:
        guard += 1
        out("  0x%X: %s" % (ea, safe(idc.generate_disasm_line, ea, 0)))
        ea = idc.next_head(ea, hi + 1)

def find_start_backward(ea, max_back=0x2000):
    # scan backward for common prologues; first hit wins
    cand = ea
    while cand >= ea - max_back:
        b = ida_bytes.get_byte(cand)
        if b == 0x55:  # push ebp
            nb = ida_bytes.get_byte(cand + 1)
            if nb in (0x8B, 0x89, 0x81, 0x83, 0x57, 0x56, 0x53, 0xEC, 0xFF, 0xE8, 0x68):
                return cand
        elif b == 0x8B and ida_bytes.get_byte(cand + 1) == 0xFF:  # mov edi, edi
            return cand
        cand = ida_bytes.prev_head(cand)
        if cand == idaapi.BADADDR:
            break
    return None

def ptr_table(lo, hi):
    out("== POINTER TABLE [0x%X, 0x%X] ==" % (lo, hi))
    ea = lo
    while ea <= hi:
        v = ida_bytes.get_dword(ea)
        target = ""
        if 0x400000 < v < 0xF40000:
            s = safe(ida_bytes.get_strlit_contents, v, 0)
            if s:
                target = repr(s)
            else:
                nm = ida_name.get_name(v)
                if nm:
                    target = nm
        out("  0x%X: 0x%08X %s" % (ea, v, target))
        ea += 4

def main():
    out("=== PASS2 TARGET ===")
    out("XREF=0x%X" % XREF_EA)

    # 1) pointer table hinted by raw bytes after the string
    ptr_table(0x998BD0, 0x998C40)

    # 2) disasm around the xref
    out("")
    out("== DISASM 0x874B40..0x874C40 ==")
    disasm_range(0x874B40, 0x874C40)

    # 3) enclosing function: backtrack for prologue
    st = find_start_backward(XREF_EA)
    out("")
    out("== enclosing func backtrack ==")
    out("candidate start=0x%X" % st)
    if st:
        out("get_func(0x%X)=%s" % (st, ida_funcs.get_func(st)))
        # create function there if none
        if ida_funcs.get_func(st) is None:
            out("add_func(0x%X) -> %s" % (st, safe(ida_funcs.add_func, st)))
        f = ida_funcs.get_func(st)
        if f:
            out("func 0x%X-0x%X name=%s" % (f.start_ea, f.end_ea, ida_name.get_name(f.start_ea)))
            out("")
            out("--- DECOMPILE enclosing func ---")
            out(decomp(f.start_ea))

    # 4) helpers
    for h in (0x433890, 0x873CD0):
        out("")
        out("=== HELPER 0x%X name=%s ===" % (h, ida_name.get_name(h)))
        out("range=%s" % (safe(lambda: "%X-%X" % (ida_funcs.get_func(h).start_ea, ida_funcs.get_func(h).end_ea))))
        out("--- decompile ---")
        out(decomp(h))
        out("--- xrefs to it ---")
        n = 0
        for x in idautils.XrefsTo(h):
            f2 = ida_funcs.get_func(x.frm)
            nm = ida_name.get_name(f2.start_ea) if f2 else "(nofunc)"
            out("  <- 0x%X %s" % (x.frm, nm))
            n += 1
        out("xrefs total=%d" % n)

    # 5) xrefs of the other state strings (cluster check)
    out("")
    out("== XREFS of state strings ==")
    for s_ea, s_name in ((0xA84330,"RESULT_COME"), (0xA8433C,"DEFEAT_DOWN_LOOP"),
                         (0xA84350,"VICTORY_UP_LOOP"), (0xA84360,"RANK_UP"),
                         (0xA84368,"RESULT_CHARACTER"), (0xA843A4,"COUNT_DOWN"),
                         (0xA844C4,"RESULT_RANK2"), (0xA844D4,"RESULT_RANK1"),
                         (0xA844EC,"RESULT_SCORE_UP_LOOP"), (0xA84598,"REWARD_ICON_OFF"),
                         (0xA845A8,"REWARD_BOX_SET"), (0xA845CC,"REWARD_DIVIDE")):
        out("'%s' @" % s_name)
        for x in idautils.XrefsTo(s_ea):
            f2 = ida_funcs.get_func(x.frm)
            nm = ida_name.get_name(f2.start_ea) if f2 else "(nofunc)"
            out("    <- 0x%X kind=%d func=%s | %s" % (x.frm, x.type, nm, safe(idc.generate_disasm_line, x.frm, 0)))

    # 6) caller chain from enclosing func
    if st:
        f = ida_funcs.get_func(st)
        if f:
            out("")
            out("== CALLERS of enclosing 0x%X ==" % f.start_ea)
            seen = set()
            def walk(ea, depth):
                if depth > 3 or ea in seen:
                    return
                seen.add(ea)
                out("L%d func 0x%X %s (%X-%X)" % (depth, ea, ida_name.get_name(ea),
                    ida_funcs.get_func(ea).start_ea if ida_funcs.get_func(ea) else 0,
                    ida_funcs.get_func(ea).end_ea if ida_funcs.get_func(ea) else 0))
                for x in idautils.XrefsTo(ea):
                    f2 = ida_funcs.get_func(x.frm)
                    nm = ida_name.get_name(f2.start_ea) if f2 else "(nofunc)"
                    out("    <- 0x%X kind=%d func=%s | %s" % (x.frm, x.type, nm, safe(idc.generate_disasm_line, x.frm, 0)))
                    if f2 and (x.type in (idc.fl_CN, idc.fl_CF, idc.fl_JF, idc.fl_JN)):
                        walk(f2.start_ea, depth + 1)
            walk(f.start_ea, 1)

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