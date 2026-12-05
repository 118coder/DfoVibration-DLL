# DfoVibration_OLD - SA-STR pass 6: confirm sound core + tag db + caller types
import idaapi, idc, idautils, ida_nalt, ida_segment, ida_bytes, ida_ida, ida_hexrays, os, traceback

OUT = os.environ.get("DSTR_OUT", r"E:\LX\DfoVibration_OLD\数据分析结果\sa_dstr_final2.txt")
lines = []
def out(s=""):
    lines.append(str(s))

def decompile(ea):
    try:
        cf = ida_hexrays.decompile(ea)
        return str(cf)
    except Exception as e:
        return "<decompile err %r>" % e

def main():
    out("=== sub_90DF30 (sound player core) head === ")
    s = decompile(0x90DF30)
    for ln in s.split("\n")[:80]:
        out(ln)
    out("xrefs of sub_90DF30:")
    for x in list(idautils.XrefsTo(0x90DF30))[:15]:
        out("  0x%X %s" % (x.frm, idc.get_func_name(x.frm) or "?"))

    out("")
    out("=== AudioTagDatabase / sound_log.txt strings + xrefs ===")
    for s in idautils.Strings():
        try:
            ss = str(s)
        except Exception:
            continue
        if "AudioTagDatabase" in ss or "sound_log" in ss or ss.strip() == "Music":
            xr = list(idautils.XrefsTo(s.ea))
            out("  str@0x%X '%s' xrefs=%d" % (s.ea, ss[:80], len(xr)))
            for x in xr[:5]:
                out("    xref 0x%X %s" % (x.frm, idc.get_func_name(x.frm) or "?"))

    out("")
    out("=== sub_4BCA70 xref sites (0x674135 / 0x6B1EA4 / 0x6C6CF4) context ===")
    for ea in [0x674135, 0x6B1EA4, 0x6C6CF4]:
        seg = ida_segment.getseg(ea)
        segn = ida_segment.get_segm_name(seg) if seg else "?"
        fn = idc.get_func_name(ea)
        out("  0x%X seg=%s func=%s" % (ea, segn, fn or "?"))
        b = ida_bytes.get_bytes(ea - 8, 24)
        if b:
            out("    bytes: " + " ".join("%02X" % c for c in b))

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