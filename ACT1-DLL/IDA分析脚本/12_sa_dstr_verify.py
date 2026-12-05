# DfoVibration_OLD - SA-STR pass 4: decisive verification
#  1) PE section mapping VA<->file offset (explain 0x5FC048 confusion)
#  2) content at VA 0x9FC000 area + file offset 0x5FC000 area
#  3) decompile key functions: sub_4356D0 (SoundPacks loader), sub_8CCC70 (*.npk enum), sub_4BCA70 (R_STAGE_FINALE)
#  4) strings: ActiveStatusTable / sprite_ / pack naming conventions
import idaapi, idc, idautils, ida_nalt, ida_segment, ida_bytes, ida_ida, ida_hexrays, os, traceback

OUT = os.environ.get("DSTR_OUT", r"E:\LX\DfoVibration_OLD\数据分析结果\sa_dstr_verify.txt")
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
    out("=== PE SECTION MAPPING (VA <-> file offset) ===")
    # parse PE headers manually
    try:
        import ida_idaapi
        fsize = ida_nalt.get_input_file_size()
        # read DOS header via get_bytes at image base? better use loader input file offset base
        ef = ida_loader.get_loader_file_offset(0x400000)
        out("loader file offset of imagebase 0x400000: 0x%X (ef=%s)" % (ef, ef))
        # PE header at file offset: try reading bytes 0..0x400
        pe_off = None
        for i in range(0, 0x1000, 0x200):
            b = ida_bytes.get_bytes(0x400000 + i, 0x200)
            if b and b[0] == 0x4D and b[1] == 0x5A:
                pe_off = i
                break
        out("mz at image+0x%X" % pe_off)
    except Exception as e:
        out("pe scan err %r" % e)

    # simpler: use known string VA + raw file hit to establish mapping
    out("")
    out("=== mapping sanity: string VA vs raw-file offset ===")
    out("str 'Effect/Animation/StrengthHandStrike/damage.ani' @VA 0x9FD42C")
    out("  if file_offset = VA - 0x400000 -> raw 0x5FD42C (plaintext region!)")
    out("  => user's '0x5FC048' is likely a FILE OFFSET, not a VA")
    out("dump VA 0x9FC000-0x9FC400 (same as raw 0x5FC000-0x5FC400):")
    out(hexdump(0x9FC000, 0x400))

    out("")
    out("=== strings around SoundPacks/audio.xml (0x99BA2C-0x99BA70) ===")
    out(hexdump(0x99BA2C, 0x60))

    out("")
    out("=== sub_4356D0 (SoundPacks/audio.xml loader) DECOMPILED ===")
    out(decompile(0x4356D0))

    out("")
    out("=== sub_4356D0 xrefs (callers) ===")
    for x in list(idautils.XrefsTo(0x4356D0))[:12]:
        out("  xref 0x%X %s" % (x.frm, idc.get_func_name(x.frm) or "?"))
    # dump the string table right before sub_4356D0's refs
    out("")
    out("=== strings near 0x99BA34 (String.lst / SoundPacks / audio.xml) ===")
    for s in idautils.Strings():
        if 0x99B9F0 <= s.ea <= 0x99BA90:
            out("  str@0x%X '%s'" % (s.ea, str(s)[:120]))

    out("")
    out("=== sub_8CCC70 (*.npk enum) DECOMPILED ===")
    out(decompile(0x8CCC70))
    for x in list(idautils.XrefsTo(0x8CCC70))[:12]:
        out("  xref 0x%X %s" % (x.frm, idc.get_func_name(x.frm) or "?"))

    out("")
    out("=== sub_4BCA70 (R_STAGE_FINALE handler) DECOMPILED ===")
    out(decompile(0x4BCA70))
    for x in list(idautils.XrefsTo(0x4BCA70))[:12]:
        out("  xref 0x%X %s" % (x.frm, idc.get_func_name(x.frm) or "?"))
    out("string R_STAGE_FINALE @0x99FBD0 xrefs:")
    for x in list(idautils.XrefsTo(0x99FBD0))[:12]:
        out("  xref 0x%X %s" % (x.frm, idc.get_func_name(x.frm) or "?"))

    out("")
    out("=== ActiveStatusTable / sprite pack naming conventions ===")
    for s in idautils.Strings():
        try:
            ss = str(s)
        except Exception:
            continue
        sl = ss.lower()
        if "activestatustable" in sl or ("sprite_" in sl) or (".npk" in sl) or ("soundpack" in sl):
            out("  str@0x%X '%s'" % (s.ea, ss[:140]))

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