# DfoVibration_OLD - SA-STR pass 2: dump raw region + ascii runs + look at 0x5FC048
import idaapi, idc, idautils, ida_nalt, ida_segment, ida_bytes, ida_ida, os, traceback

OUT = os.environ.get("DSTR_OUT", r"E:\LX\DfoVibration_OLD\数据分析结果\sa_dstr_region.txt")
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
        res.append("0x%08X  %-*s  %s" % (ea + i, bytes_per_line * 3, hexs, asc))
    return "\n".join(res)

def ascii_runs(ea, n, minlen=6, maxruns=20):
    b = ida_bytes.get_bytes(ea, n)
    if b is None:
        return []
    runs = []
    cur = []
    for i, c in enumerate(b):
        if 32 <= c < 127:
            cur.append((ea + i, c))
        else:
            if len(cur) >= minlen:
                runs.append(cur)
            cur = []
    if len(cur) >= minlen:
        runs.append(cur)
    return runs[:maxruns]

def main():
    out("=== INPUT ===")
    out("Input file: %s" % ida_nalt.get_input_file_path())
    out("min_ea=0x%X max_ea=0x%X" % (ida_ida.inf_get_min_ea(), ida_ida.inf_get_max_ea()))

    for base in [0x5FC048]:
        seg = ida_segment.getseg(base)
        if seg:
            out("seg of 0x%X: 0x%X-0x%X name=%s perm=%d" % (base, seg.start_ea, seg.end_ea,
                ida_segment.get_segm_name(seg), seg.perm))
        else:
            out("0x%X not in segment!" % base)

    out("")
    out("=== exact bytes at 0x5FC048 (+/- 48 bytes) ===")
    out(hexdump(0x5FC018, 96))

    out("")
    out("=== ascii runs scan 0x5F8000-0x5FE000 (minlen 6) ===")
    runs = ascii_runs(0x5F8000, 0x5FE000 - 0x5F8000, minlen=6, maxruns=60)
    out("run_count=%d" % len(runs))
    for r in runs:
        s = "".join(chr(c) for _, c in r)
        out("ascii@0x%X len=%d '%s'" % (r[0][0], len(r), s[:140]))

    out("")
    out("=== full hexdump 0x5FC000-0x5FCC00 ===")
    out(hexdump(0x5FC000, 0x5FCC00 - 0x5FC000))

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