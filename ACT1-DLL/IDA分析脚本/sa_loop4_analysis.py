# DfoVibration_OLD - sa_loop pass4: rebuild real function + helpers + score source + callers
import idaapi, idc, idautils, ida_funcs, ida_hexrays, ida_bytes, ida_name, os, traceback

OUT_PATH = os.environ.get("SA_LOOP_OUT4", None)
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

def disasm_range(lo, hi, max_items=4000):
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
    out("=== PASS4 === XREF=0x%X" % XREF_EA)

    # remove my pass1/pass3 fragments, rebuild true function
    for ea in (0x874960, 0x874BF0):
        f = ida_funcs.get_func(ea)
        if f:
            out("del_func(0x%X) name=%s -> %s" % (ea, ida_name.get_name(ea), safe(ida_funcs.del_func, ea)))
    st = 0x874960
    out("add_func(0x%X) -> %s" % (st, safe(ida_funcs.add_func, st)))
    f = ida_funcs.get_func(st)
    if f:
        out("rebuild func 0x%X-0x%X name=%s size=%d" % (f.start_ea, f.end_ea, ida_name.get_name(f.start_ea), f.end_ea - f.start_ea))
    else:
        out("REBUILD FAILED")

    # decompile merged
    if f:
        out("")
        out("--- DECOMPILE merged 0x%X ---" % f.start_ea)
        p = decomp(f.start_ea)
        out(p)
        out("")
        for kw in ("for (", "while (", "800", "0x320", "0x821F", "33311", "188"):
            c = p.count(kw)
            if c:
                out("[pseudo] '%s' x%d" % (kw, c))
        out("")
        out("== float ops in merged func ==")
        ea = f.start_ea
        guard = 0
        while ea < f.end_ea and guard < 60000:
            guard += 1
            mnem = idc.print_insn_mnem(ea)
            if mnem in ("fld", "fstp", "fild", "fmul", "fadd", "fsub", "fdiv", "fld1", "fldz"):
                out("  0x%X: %s %s" % (ea, mnem, idc.print_operand(ea, 0)))
            ea = idc.next_head(ea, f.end_ea)
        out("")
        out("== global operand reads (mov/lea/cmp with ds: addresses) ==")
        ea = f.start_ea
        guard = 0
        while ea < f.end_ea and guard < 60000:
            guard += 1
            d = idc.generate_disasm_line(ea, 0)
            if d and ("ds:" in d or "dword_BF1648" in d or "dword_D18" in d or "dword_BF" in d):
                out("  0x%X: %s" % (ea, d))
            ea = idc.next_head(ea, f.end_ea)
        out("")
        out("== callers of merged entry 0x%X ==" % f.start_ea)
        n = 0
        for x in idautils.XrefsTo(f.start_ea):
            f2 = ida_funcs.get_func(x.frm)
            nm = ida_name.get_name(f2.start_ea) if f2 else "(nofunc)"
            out("  <- 0x%X kind=%d func=%s | %s" % (x.frm, x.type, nm, safe(idc.generate_disasm_line, x.frm, 0)))
            n += 1
        out("callers total=%d" % n)

    # helpers decode
    for h, tag in ((0x4338D0, "sub_4338D0 numeric-state setter"),
                   (0x90DF30, "sub_90DF30 inner state runner"),
                   (0x8F3F60, "sub_8F3F60 timer getter"),
                   (0x873BF0, "sub_873BF0 state0 handler")):
        out("")
        out("=== %s 0x%X ===" % (tag, h))
        out("--- decompile ---")
        out(decomp(h))
        out("--- callers (first 20) ---")
        nn = 0
        for x in idautils.XrefsTo(h):
            f2 = ida_funcs.get_func(x.frm)
            nm = ida_name.get_name(f2.start_ea) if f2 else "(nofunc)"
            if nn < 20:
                out("  <- 0x%X %s" % (x.frm, nm))
            nn += 1
        out("callers total=%d" % nn)

    # score source: dword_D1859C / dword_BF1648 identity
    for g_e, g_n in ((0xD1859C, "dword_D1859C"), (0xBF1648, "dword_BF1648")):
        out("")
        out("== %s (0x%X) xrefs around result UI region ===" % (g_n, g_e))
        n = 0
        for x in idautils.XrefsTo(g_e):
            frm = x.frm
            if 0x870000 <= frm <= 0x878000:
                out("  <- 0x%X | %s" % (frm, safe(idc.generate_disasm_line, frm, 0)))
                n += 1
        out("region xrefs=%d" % n)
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