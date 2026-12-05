# DfoVibration_OLD - SA-STR pass 5 (final verification)
#  1) sub_433890 (sound/event tag player) decompile + string-table dump near it
#  2) sub_72A720 (ActiveStatusTable_ex.etc loader)
#  3) .vmp0/.SCY raw content overview (any encrypted string data?)
#  4) callers of sub_4BCA70 (R_STAGE_FINALE trigger points)
#  5) dump plaintext 'sound tag' style tokens (uppercase with _) near R_STAGE_FINALE & KILL_WAVE_LOOP
import idaapi, idc, idautils, ida_nalt, ida_segment, ida_bytes, ida_ida, ida_hexrays, os, traceback

OUT = os.environ.get("DSTR_OUT", r"E:\LX\DfoVibration_OLD\数据分析结果\sa_dstr_final.txt")
lines = []
def out(s=""):
    lines.append(str(s))

def hexdump(ea, n, bytes_per_line=16):
    b = ida_bytes.get_bytes(ea, n)
    if b is None:
        return "<no bytes @0x%X>" % ea
    res = []
    for i in range(0, n, bytes_per_line):
        chunk = b[i:i+bytes_per_line]
        hexs = " ".join("%02X" % c for c in chunk)
        asc = "".join(chr(c) if 32 <= c < 127 else "." for c in chunk)
        res.append("0x%08X  %-*s  %s" % (ea + i, bytes_per_line*3, hexs, asc))
    return "\n".join(res)

def decompile(ea):
    try:
        cf = ida_hexrays.decompile(ea)
        return str(cf)
    except Exception as e:
        return "<decompile err %r>" % e

def main():
    out("=== INPUT ===")
    out("Input: %s" % ida_nalt.get_input_file_path())
    out("min_ea=0x%X max_ea=0x%X" % (ida_ida.inf_get_min_ea(), ida_ida.inf_get_max_ea()))

    out("")
    out("=== sub_433890 (aRStageFinale passed here) DECOMPILED ===")
    out(decompile(0x433890))
    out("xrefs:")
    for x in list(idautils.XrefsTo(0x433890))[:15]:
        out("  0x%X %s" % (x.frm, idc.get_func_name(x.frm) or "?"))

    out("")
    out("=== sub_72A720 (Etc/ActiveStatusTable_ex.etc loader) DECOMPILED (head 120 lines) ===")
    s = decompile(0x72A720)
    for ln in s.split("\n")[:120]:
        out(ln)
    out("xrefs:")
    for x in list(idautils.XrefsTo(0x72A720))[:12]:
        out("  0x%X %s" % (x.frm, idc.get_func_name(x.frm) or "?"))

    out("")
    out("=== .vmp0 (0xF33000-0xF38000) & .SCY (0xF39000-0xF3C000) overview ===")
    out(hexdump(0xF33000, 0x200))
    out("...")
    out(hexdump(0xF39000, 0x200))

    out("")
    out("=== sub_4BCA70 callers ===")
    for x in list(idautils.XrefsTo(0x4BCA70))[:20]:
        out("  xref 0x%X %s" % (x.frm, idc.get_func_name(x.frm) or "?"))
        # decompile caller head
        fn = idc.get_func_name(x.frm)
        if fn and fn.startswith("sub_"):
            try:
                c = ida_hexrays.decompile(x.frm)
                txt = str(c)
                out("    [caller %s head:]" % fn)
                for ln in txt.split("\n")[12:40]:
                    out("      " + ln)
            except Exception as e:
                out("    decompile err %r" % e)

    out("")
    out("=== sound-tag style tokens (all-caps _ tokens) near R_STAGE_FINALE / KILL_WAVE_LOOP ===")
    for s in idautils.Strings():
        try:
            ss = str(s)
        except Exception:
            continue
        ea = s.ea
        if 0x99F000 <= ea <= 0x9AC000 or 0x9AC5C0 <= ea <= 0x9AD000:
            # all-upper short token
            toks = ss.split()
            for t in toks:
                if len(t) >= 4 and t.isupper() and "_" in t and all(c.isalnum() or c == "_" for c in t):
                    out("  @0x%X '%s'" % (ea, t))
                    break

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