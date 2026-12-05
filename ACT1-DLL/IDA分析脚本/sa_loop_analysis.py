# DfoVibration_OLD - sa_loop: RESULT_SCORE_UP_LOOP chain analysis
# usage: idat.exe -A -S"<this script>" -L<log> <copy.i64>
# Target: str@0xA844EC 'RESULT_SCORE_UP_LOOP', xref@0x874BF0
import idaapi, idc, idautils, ida_funcs, ida_hexrays, ida_bytes, ida_segment, ida_name, os, traceback

OUT_PATH = os.environ.get("SA_LOOP_OUT", None)
STR_EA = 0xA844EC
XREF_EA = 0x874BF0
lines = []

def out(s=""):
    lines.append(str(s))

def safe(fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception as e:
        return "<ERR %r>" % e

def func_of(ea):
    return ida_funcs.get_func(ea)

def decomp(ea):
    try:
        c = ida_hexrays.decompile(ea)
        return str(c)
    except Exception as e:
        return "<DECOMPILE ERR %r>" % e

def walk_callers(func_start, depth, seen):
    if depth > 3 or func_start in seen:
        return
    seen.add(func_start)
    out("")
    out("== CALLER LEVEL %d: func 0x%X ==" % (depth, func_start))
    out("name=%s seg=%s" % (ida_name.get_name(func_start), idc.get_segm_name(func_start)))
    for x in idautils.XrefsTo(func_start):
        t = x.type
        tname = {idc.fl_CN: 'CN', idc.fl_CF: 'CF', idc.fl_JF: 'JF', idc.fl_JN: 'JN'}.get(t, "type%d" % t)
        frm = x.frm
        f2 = ida_funcs.get_func(frm)
        f2name = ida_name.get_name(f2.start_ea) if f2 else "(no func)"
        out("  xref<- 0x%X type=%s seg=%s func=%s disasm: %s" % (
            frm, tname, idc.get_segm_name(frm), f2name,
            safe(idc.generate_disasm_line, frm, 0)))
        if f2 and t in (idc.fl_CN, idc.fl_CF, idc.fl_JF, idc.fl_JN) and f2.start_ea not in seen:
            walk_callers(f2.start_ea, depth + 1, seen)

def scan_strings(lo, hi, tag):
    out("")
    out("== STRINGS in [0x%X, 0x%X] (%s) ==" % (lo, hi, tag))
    cnt = 0
    for s in idautils.Strings():
        ea = s.ea
        if lo <= ea <= hi:
            cnt += 1
            ss = safe(str, s)
            out("  str@0x%X len=%d '%s'" % (ea, s.length, ss))
    out("total=%d" % cnt)

def scan_all_substrings(sub):
    out("")
    out("== ALL strings containing '%s' ==" % sub)
    n = 0
    for s in idautils.Strings():
        ss = safe(str, s)
        if ss and sub in ss.upper():
            n += 1
            xr = len(list(idautils.XrefsTo(s.ea)))
            out("  str@0x%X '%s' xr=%d" % (s.ea, ss, xr))
    out("total=%d" % n)

def main():
    out("=== TARGET ===")
    out("STR=0x%X XREF=0x%X" % (STR_EA, XREF_EA))
    out("rawbytes@str: %r" % safe(ida_bytes.get_bytes, STR_EA, 64))
    out("str seg=%s | xref seg=%s" % (idc.get_segm_name(STR_EA), idc.get_segm_name(XREF_EA)))

    # 1) neighbor strings (+/-2KB around the string; extra-wide 4KB to be safe)
    scan_strings(STR_EA - 0x800, STR_EA + 0x800, "RESULT_SCORE_UP_LOOP +- 2KB")

    # 2) whole-file series
    scan_all_substrings("RESULT_SCORE")
    scan_all_substrings("SCORE_SCROLL")
    scan_all_substrings("SCROLL_STATE")

    # 3) function containing the xref
    f = func_of(XREF_EA)
    out("")
    out("=== FUNC at 0x%X ===" % XREF_EA)
    if f is None:
        out("no function at 0x%X; trying add_func" % XREF_EA)
        out("add_func result=%s" % safe(ida_funcs.add_func, XREF_EA))
        f = func_of(XREF_EA)
    if f:
        out("func range 0x%X-0x%X name=%s" % (f.start_ea, f.end_ea, ida_name.get_name(f.start_ea)))
        out("")
        out("--- DECOMPILE of func 0x%X ---" % f.start_ea)
        p = decomp(f.start_ea)
        out(p)
        out("")
        out("--- CALLS & GLOBAL OPERANDS inside func (linear scan) ---")
        ea = f.start_ea
        guard = 0
        while ea < f.end_ea and guard < 40000:
            guard += 1
            mnem = idc.print_insn_mnem(ea)
            if mnem in ("call", "push", "mov", "lea", "cmp", "jmp", "jz", "jnz"):
                ops = [idc.print_operand(ea, n) for n in range(2)]
                interesting = []
                for o in ops:
                    if o.startswith("0x") or o.startswith("offset") or o.startswith("sub_") or o.startswith("dword_") or o.startswith("byte_"):
                        interesting.append(o)
                if interesting:
                    out("  0x%X: %s %s | %s" % (ea, mnem, "; ".join(interesting), "; ".join(ops)))
            ea = idc.next_head(ea, f.end_ea)
        # 5) loops in pseudocode (grep text)
        out("")
        for kw in ("for (", "while (", "do", "for ("):
            cnt = p.count(kw)
            if cnt:
                out("pseudocode contains '%s' x%d" % (kw, cnt))
    else:
        out("still no function; raw disasm window around xref:")
        for ea in range(XREF_EA - 0x30, XREF_EA + 0x100):
            out("  0x%X: %s" % (ea, safe(idc.generate_disasm_line, ea, 0)))

    # 4) caller tree
    if f:
        out("")
        out("=== CALLER TREE (3 levels) ===")
        walk_callers(f.start_ea, 1, set())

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