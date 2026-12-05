# DfoVibration_OLD - SA-STR pass 3: sound/status string survey + xrefs
#  - list all strings containing sound/audio/wav/snd/finale/activestatus/status/onAttack
#  - xrefs for key strings (SoundPacks, audio.xml, *.npk, String.lst)
#  - hexdump around key string region
import idaapi, idc, idautils, ida_nalt, ida_segment, ida_bytes, ida_ida, ida_hexrays, os, traceback

OUT = os.environ.get("DSTR_OUT", r"E:\LX\DfoVibration_OLD\数据分析结果\sa_dstr_sound.txt")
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

def main():
    out("=== INPUT ===")
    out("Input: %s" % ida_nalt.get_input_file_path())
    out("min_ea=0x%X max_ea=0x%X" % (ida_ida.inf_get_min_ea(), ida_ida.inf_get_max_ea()))

    keys = ["sound", "audio", "wav", "snd", "finale", "activestatus", "npk", "music", "bgm", "ost"]
    found = {}
    for s in idautils.Strings():
        ea = s.ea
        try:
            ss = str(s)
        except Exception:
            continue
        sl = ss.lower()
        for k in keys:
            if k in sl:
                found.setdefault(k, []).append((ea, ss))
    for k in keys:
        lst = found.get(k, [])
        out("")
        out("=== '%s' strings: %d ===" % (k, len(lst)))
        for ea, ss in lst[:40]:
            out("  str@0x%X '%s'" % (ea, ss[:200]))

    # key string xrefs
    targets = []
    for s in idautils.Strings():
        try:
            ss = str(s)
        except Exception:
            continue
        for t in ["SoundPacks", "audio.xml", "*.npk", "String.lst", "finale", "sounds", "snd_", "play_sound"]:
            if t in ss:
                targets.append((s.ea, ss))
    out("")
    out("=== key sound-string xrefs ===")
    for ea, ss in targets[:30]:
        xr = list(idautils.XrefsTo(ea))
        out("str@0x%X '%s' xrefs=%d" % (ea, ss[:100], len(xr)))
        for x in xr[:6]:
            fn = idc.get_func_name(x.frm) or "?"
            out("   xref 0x%X %s" % (x.frm, fn))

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