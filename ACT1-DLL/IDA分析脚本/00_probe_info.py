# DfoVibration_OLD - idat batch probe v2: module info + imports + key-string xrefs
# usage: idat.exe -A -S"<this script>" -L<log> <copy.i64>
import idaapi, idc, idautils, ida_nalt, ida_segment, ida_bytes, os, traceback

out_path = os.environ.get("PROBE_OUT", None)
lines = []

def out(s=""):
    lines.append(str(s))

def safe(fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception as e:
        return "<ERR %r>" % e

def main():
    out("=== MODULE INFO ===")
    out("Input file: %s" % safe(ida_nalt.get_input_file_path))
    try:
        import ida_ida
        out("procname=%s filetype=%s start_ea=0x%X min_ea=0x%X max_ea=0x%X" % (
            safe(ida_ida.inf_get_procname), safe(ida_ida.inf_get_filetype),
            safe(ida_ida.inf_get_start_ea), safe(ida_ida.inf_get_min_ea),
            safe(ida_ida.inf_get_max_ea)))
    except Exception as e:
        out("inf attrs err %r" % e)

    out("=== SEGMENTS ===")
    for seg in idautils.Segments():
        s = ida_segment.getseg(seg)
        name = safe(ida_segment.get_segm_name, s)
        out("seg 0x%X-0x%X %s perm=%d" % (s.start_ea, s.end_ea, name, s.perm))

    out("=== IMPORTS (entries, first 200) ===")
    cnt = 0
    for t in idautils.Entries():
        try:
            t = tuple(t)
            if len(t) == 3:
                ea, name, ordn = t
            elif len(t) == 4:
                ea, name, ordn, _ = t
            elif len(t) == 2:
                ea, name = t; ordn = -1
            else:
                ea = t[0]; name = str(t[1:]); ordn = -1
            if cnt < 200:
                out("entry 0x%X %s ord=%d" % (ea, name, ordn))
            cnt += 1
        except Exception as e:
            out("entry parse err: %r %r" % (e, t))
            break
    out("entries_total=%d" % cnt)

    out("=== KEY STRING XREFS ===")
    keys = [b"battledungeon_result", b"Combo.img", b"result.img", b"sprite/interface",
            b"sprite/Common/Etc/Combo", b"SCORE_", b"R_STAGE_FINALE"]
    strmap = {}
    for s in idautils.Strings():
        ea = s.ea
        try:
            ss = str(s)
        except Exception:
            continue
        sl = ss.lower()
        for k in keys:
            kl = k.decode('ascii', 'ignore').lower()
            if kl in sl:
                strmap.setdefault(k, []).append((ea, ss[:160]))
    for k in keys:
        lst = strmap.get(k, [])
        out("[str] %s -> %d" % (k, len(lst)))
        for ea, ss in lst[:20]:
            out("   str@0x%X '%s'" % (ea, ss))
            # xrefs to this string
            xr = list(idautils.XrefsTo(ea))
            out("   xrefs=%d" % len(xr))
            for x in xr[:10]:
                fn = idc.get_func_name(x.frm)
                out("      xref 0x%X from 0x%X %s" % (x.frm, x.frm, fn))

    out("=== DONE ===")

try:
    main()
except Exception as e:
    out("EXCEPTION: %r" % e)
    out(traceback.format_exc())

data = "\n".join(lines)
if out_path:
    with open(out_path, "w", encoding="utf-8", errors="replace") as f:
        f.write(data)
else:
    print(data)
idc.qexit(0)