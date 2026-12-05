# DfoVibration_OLD - sa_loop pass6: score source (logic writer) + top callers + getter
import idaapi, idc, idautils, ida_funcs, ida_hexrays, ida_bytes, ida_name, os, traceback

OUT_PATH = os.environ.get("SA_LOOP_OUT6", None)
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

def disasm_range(lo, hi, max_items=400):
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
    out("=== PASS6 ===")

    # 1) animated-value getter
    out("=== sub_418260 (animated display getter) ===")
    out("--- decompile ---")
    out(decomp(0x418260))
    out("callers=%d" % len(list(idautils.XrefsTo(0x418260))))

    # 2) score table writers: B53AB8..B53AF4 (16 dwords) - who writes them
    out("")
    out("== writers of B53AB8..B53AF4 cluster ===")
    n = 0
    for g in range(0xB53AB8, 0xB53AF8, 4):
        for x in idautils.XrefsTo(g):
            f2 = ida_funcs.get_func(x.frm)
            nm = ida_name.get_name(f2.start_ea) if f2 else "(nofunc)"
            d = safe(idc.generate_disasm_line, x.frm, 0)
            if d and ("mov" in d) and ("ds:" in d) and ("dword_%X" % g not in d or "mov" == idc.print_insn_mnem(x.frm).lower()):
                pass
            out("  <- 0x%X (0xB53A%X) %s | %s" % (x.frm, g & 0xFF, nm, d))
            n += 1
    out("total=%d" % n)

    # 3) aMResult string value
    out("")
    for s in idautils.Strings():
        ea = s.ea
        try:
            ss = str(s)
        except Exception:
            continue
        if ss in ("RESULT_COME", "aMResult") or "MResult" in ss:
            out("str@0x%X '%s' xr=%d" % (ea, ss, len(list(idautils.XrefsTo(ea)))))

    # 4) top callers: sub_419420 callers (1 level) + disasm at score-prep site before sub_89D0D0 call
    out("")
    out("== callers of sub_419420 (1 level) ==")
    for x in idautils.XrefsTo(0x419420):
        f2 = ida_funcs.get_func(x.frm)
        nm = ida_name.get_name(f2.start_ea) if f2 else "(nofunc)"
        out("  <- 0x%X kind=%d %s | %s" % (x.frm, x.type, nm, safe(idc.generate_disasm_line, x.frm, 0)))
    out("")
    out("== disasm 0x4235B0-0x423610 (prep before sub_89D0D0 call) ==")
    disasm_range(0x4235B0, 0x423610)

    # 5) UI data writes in merged func: mov [esi+10Xh] writes
    out("")
    out("== writes to [esi+...] members in merged func 0x874960-0x875AAA ==")
    f = ida_funcs.get_func(0x874960)
    if not f:
        out("no func; add")
        ida_funcs.add_func(0x874960)
        f = ida_funcs.get_func(0x874960)
    ea = f.start_ea
    guard = 0
    while ea < f.end_ea and guard < 60000:
        guard += 1
        d = idc.generate_disasm_line(ea, 0)
        if d and d.startswith("mov") and "[esi+" in d and "mov [" in d:
            out("  0x%X: %s" % (ea, d))
        ea = idc.next_head(ea, f.end_ea)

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