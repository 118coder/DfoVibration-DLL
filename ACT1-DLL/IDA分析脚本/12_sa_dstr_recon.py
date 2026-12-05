# DfoVibration_OLD - SA-STR recon pass 1:
#  1) locate all "dstr" strings (plaintext) and their xref contexts
#  2) dump raw bytes around 0x5FC048 (+/- 2KB) for cipher analysis
# usage: idat.exe -A -S"<this script>" -L<log> <copy.i64>
import idaapi, idc, idautils, ida_nalt, ida_segment, ida_bytes, ida_hexrays, os, traceback

OUT = os.environ.get("DSTR_OUT", r"E:\LX\DfoVibration_OLD\数据分析结果\sa_dstr_result.txt")
lines = []

def out(s=""):
    lines.append(str(s))

def safe(fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception as e:
        return "<ERR %r>" % e

def hexdump(ea, n, bytes_per_line=16):
    b = ida_bytes.get_bytes(ea, n)
    if b is None:
        return "<no bytes @0x%X>" % ea
    res = []
    for i in range(0, n, bytes_per_line):
        chunk = b[i:i+bytes_per_line]
        hexs = " ".join("%02X" % c for c in chunk)
        asc = "".join(chr(c) if 32 <= c < 127 else "." for c in chunk)
        res.append("0x%08X  %-*s  %s" % (ea + i, bytes_per_line * 3, hexs, asc))
    return "\n".join(res)

def main():
    out("=== INPUT ===")
    out("Input file: %s" % safe(ida_nalt.get_input_file_path))
    import ida_ida
    out("min_ea=0x%X max_ea=0x%X" % (ida_ida.inf_get_min_ea(), ida_ida.inf_get_max_ea()))

    out("")
    out("=== ALL 'dstr' STRINGS (substring) + xrefs ===")
    hits = []
    for s in idautils.Strings():
        ea = s.ea
        try:
            ss = str(s)
        except Exception:
            continue
        if "dstr" in ss.lower():
            hits.append((ea, ss))
            seg = ida_segment.getseg(ea)
            segn = safe(ida_segment.get_segm_name, seg) if seg else "?"
            xr = list(idautils.XrefsTo(ea))
            out("str@0x%X seg=%s len=%d '%s'" % (ea, segn, len(ss), ss))
            out("   xrefs=%d" % len(xr))
            for x in xr[:12]:
                fn = idc.get_func_name(x.frm) or "?"
                out("      xref 0x%X from 0x%X %s type=%d" % (x.frm, x.frm, fn, x.type))
    out("dstr_hits=%d" % len(hits))

    out("")
    out("=== REGION 0x5FB800-0x5FCC00 (0x5FC048 +/- ~1KB) raw bytes ===")
    out("seg info: ", end="")
    seg = ida_segment.getseg(0x5FC048)
    if seg:
        out("seg 0x%X-0x%X name=%s perm=%d" % (seg.start_ea, seg.end_ea,
            safe(ida_segment.get_segm_name, seg), seg.perm))
    else:
        out("not in any segment?")
    out("bytes @0x5FB800 (1024):")
    out(hexdump(0x5FB800, 1024))
    out("bytes @0x5FC000 (2048):")
    out(hexdump(0x5FC000, 2048))

    out("")
    out("=== probe: is there any plaintext-looking ASCII near 0x5FC048? ===")
    for off in [0x5FB000, 0x5FC000, 0x5FC800, 0x5FD000, 0x5FE000]:
        b = ida_bytes.get_bytes(off, 4096)
        if b is None:
            continue
        # find long runs of printable ASCII
        runs = []
        cur = []
        for i, c in enumerate(b):
            if 32 <= c < 127:
                cur.append((off + i, c))
            else:
                if len(cur) >= 6:
                    runs.append(cur)
                cur = []
        if len(cur) >= 6:
            runs.append(cur)
        for r in runs[:8]:
            s = "".join(chr(c) for _, c in r)
            out("ascii run @0x%X len=%d: '%s'" % (r[0][0], len(r), s[:120]))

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