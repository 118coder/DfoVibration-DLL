# DfoVibration_OLD - sa_import v2: PE header from raw file + import-dir walk in IDB + audio/sound scan
# usage: idat.exe -A -S"<this script>" -L<log> <copy.i64>   (env SA_OUT=result file, SA_RAW=raw exe path)
import idaapi, idc, idautils, ida_bytes, ida_segment, ida_hexrays, ida_nalt, os, struct, traceback

BASE = 0x400000          # image base (section1 RVA 0x1000 -> min_ea 0x401000)
out_path = os.environ.get("SA_OUT", None)
raw_path = os.environ.get("SA_RAW", r"E:\LX\DfoVibration_OLD\work\DNF_OLD.exe")
lines = []

def out(s=""):
    lines.append(str(s))

def rd(ea, n):
    try:
        b = ida_bytes.get_bytes(ea, n)
        return b if b else None
    except Exception:
        return None

def u16(ea):
    b = rd(ea, 2)
    return struct.unpack("<H", b)[0] if b and len(b) == 2 else None

def u32(ea):
    b = rd(ea, 4)
    return struct.unpack("<I", b)[0] if b and len(b) == 4 else None

def read_cstr(ea, maxlen=256):
    b = rd(ea, maxlen)
    if not b:
        return None
    end = b.find(b"\x00")
    if end < 0:
        end = len(b)
    return b[:end].decode("ascii", "replace")

def hexdump(b, per=16):
    res = []
    for i in range(0, len(b), per):
        row = b[i:i+per]
        hx = " ".join("%02X" % c for c in row)
        asc = "".join(chr(c) if 32 <= c < 127 else "." for c in row)
        res.append("%06X  %-47s  %s" % (i, hx, asc))
    return res

def fh_u16(d, off):  return struct.unpack_from("<H", d, off)[0]
def fh_u32(d, off):  return struct.unpack_from("<I", d, off)[0]

# ---------------------------------------------------------------- A. PE from raw file
def parse_pe_from_file():
    out("===== A. PE HEADER (from raw file %s) =====" % raw_path)
    try:
        with open(raw_path, "rb") as f:
            data = f.read()
    except Exception as e:
        out("!! cannot read raw file: %r" % e)
        return None
    out("file size = %d" % len(data))
    if data[:2] != b"MZ":
        out("!! not MZ"); return None
    e_lfanew = fh_u32(data, 0x3C)
    pe = e_lfanew
    out("e_lfanew = 0x%X  PE sig = %s" % (e_lfanew, data[pe:pe+4]))
    if data[pe:pe+4] != b"PE\x00\x00":
        out("!! not PE"); return None
    machine, nsects, tds, symptr, nsyms, optsize, chars = struct.unpack_from("<HHIIIHH", data, pe + 4)
    opt = pe + 24
    magic = fh_u16(data, opt)
    imagebase = fh_u32(data, opt + 28)
    entrypnt  = fh_u32(data, opt + 16)
    numrva = fh_u32(data, opt + 0x5C)
    out("machine=0x%04X nsects=%d optsize=0x%X magic=0x%04X imagebase=0x%X ep=0x%X numrva=%d"
        % (machine, nsects, optsize, magic, imagebase, entrypnt, numrva))
    dds = {}
    for i in range(numrva):
        rva, size = struct.unpack_from("<II", data, opt + 0x60 + i * 8)
        dds[i] = (rva, size)
        if rva:
            out("  DD[%02d] RVA=0x%08X Size=0x%X -> VA=0x%08X" % (i, rva, size, BASE + rva))
    sec = pe + 24 + optsize
    out("section headers @0x%X (file off 0x%X):" % (sec, sec))
    for i in range(nsects):
        o = sec + i * 40
        nm = data[o:o+8].decode("ascii", "replace").rstrip("\x00 ").rstrip()
        rva, vsize, rawptr, rawsize = struct.unpack_from("<IIII", data, o + 12)
        chars = struct.unpack_from("<I", data, o + 36)[0]
        out("  sec %-8s RVA=0x%08X VSize=0x%X RawPtr=0x%08X RawSize=0x%X chars=0x%08X"
            % (nm, rva, vsize, rawptr, rawsize, chars))
    out("---- raw PE header archive (offset 0..0x2F, and PE dir bytes) ----")
    for h in hexdump(data[:0x300])[:48]:
        out("   " + h)
    return {"dds": dds, "sections": dds_secs_off(data, sec, nsects)}

def dds_secs_off(data, sec, nsects):
    lst = []
    for i in range(nsects):
        o = sec + i * 40
        rva, vsize, rawptr, rawsize = struct.unpack_from("<IIII", data, o + 12)
        lst.append((rva, vsize, rawptr, rawsize))
    return lst

# ---------------------------------------------------------------- B. walk import dir in IDB
def walk_imports(imp_rva, imp_size):
    out("===== B. IMPORT DIRECTORY WALK =====\nImport DD: RVA=0x%X Size=0x%X -> VA=0x%X" % (imp_rva, imp_size, BASE + imp_rva))
    va = BASE + imp_rva
    raw = rd(va, imp_size)
    if raw:
        out("raw import-dir bytes (IDB) archived:")
        for h in hexdump(raw):
            out("   " + h)
    else:
        out("!! import dir NOT mapped/readable in IDB at 0x%X" % va)
        # fallback: read from file: section .SCY rawptr 0x961A00 + (0xB39674-0xB39000)=0x674
        try:
            with open(raw_path, "rb") as f:
                f.seek(0x961A00 + (imp_rva - 0xB39000))
                raw = f.read(imp_size)
            out("(read from file raw offset instead) archive:")
            for h in hexdump(raw):
                out("   " + h)
        except Exception as e:
            out("file fallback fail %r" % e)
    imports = []  # (dll, name, hint, thunk_va, iat_rva, byord)
    i = 0
    while i < 64:
        d = rd(va + i * 20, 20)
        if not d or len(d) < 20:
            out("  (desc read fail idx=%d)" % i); break
        oft, tds, fwc, name_rva, ft = struct.unpack("<IIIII", d)
        if oft == 0 and name_rva == 0 and ft == 0:
            out("  total descriptors = %d" % i); break
        dll = read_cstr(BASE + name_rva) if name_rva else "<noname>"
        out("  DESC[%d] OFT=0x%X TDS=0x%X FWC=0x%X NameRVA=0x%X FT=0x%X dll='%s'"
            % (i, oft, tds, fwc, name_rva, ft, dll))
        thunk_rva = oft if oft else ft
        if thunk_rva == 0:
            i += 1; continue
        j = 0
        while j < 20000:
            tv = u32(BASE + thunk_rva + j * 4)
            if tv is None:
                out("    (thunk read fail j=%d)" % j); break
            if tv == 0:
                break
            if tv & 0x80000000:
                nm = "ord_%d" % (tv & 0xFFFF); hint = -1; byord = 1
            else:
                hint = u16(BASE + tv); nm = read_cstr(BASE + tv + 2); byord = 0
                if nm is None: nm = "<none>"
            thunk_va = BASE + ft + j * 4
            imports.append((dll, nm, hint, thunk_va, ft + j * 4, byord))
            out("    [%d] rva=0x%X byord=%d hint=%s '%s' thunk@0x%X" % (j, tv, byord, hint, nm, thunk_va))
            j += 1
        i += 1
    return imports

# ---------------------------------------------------------------- C1/C2/C3 heuristics
def scan_dllname_strings():
    out("===== C1. DLL-name strings in image =====\n(dll-name string count follows)")
    hits = []
    for s in idautils.Strings():
        try: ss = str(s)
        except Exception: continue
        if ss.lower().endswith(".dll") and 3 < len(ss) < 64:
            hits.append((s.ea, ss))
    out("  dllstr count = %d" % len(hits))
    for ea, ss in hits:
        out("  dllstr@0x%X '%s'" % (ea, ss))
    return hits

DATA_SEGS = []   # (start,end) readable non-huge
def data_seg_ranges():
    res = []
    for s in idautils.Segments():
        seg = ida_segment.getseg(s)
        if not (seg.perm & 4):
            continue
        if s == 0x401000 and seg.end_ea == 0x998000:  # main code, skip
            continue
        res.append((s, seg.end_ea))
    out("  scan ranges: %s" % ", ".join("0x%X-0x%X" % r for r in res))
    return res

def scan_descriptors_heur(dll_cands):
    out("===== C2. heuristic import-descriptor scan =====\n(descriptor whose Name field points to a known dll-name string)")
    rvas = set()
    for ea, _ in dll_cands:
        r = ea - BASE
        if 0 < r < 0x10100000:
            rvas.add(r)
    found = 0
    for (se, ee) in data_seg_ranges():
        for va in range(se, ee - 20, 4):
            v = u32(va + 12)
            if v is None or v not in rvas:
                continue
            oft = u32(va)
            ft = u32(va + 16)
            ok_o = (oft == 0) or (0 < BASE + oft < 0x10100000 and rd(BASE + oft, 1) is not None)
            ok_f = (ft == 0) or (0 < BASE + ft < 0x10100000 and rd(BASE + ft, 1) is not None)
            if (oft or ft) and ok_o and ok_f:
                nm = read_cstr(BASE + v)
                out("  cand DESC @0x%X dll='%s' OFT=0x%X FT=0x%X" % (va, nm, oft, ft))
                found += 1
    out("  descriptor candidates = %d" % found)
    return found

def scan_hintnames():
    out("===== C3. heuristic hint/name-table scan (dword -> small hint + ASCII) =====")
    names = []
    seen = set()
    for (se, ee) in data_seg_ranges():
        for va in range(se, ee - 4, 4):
            v = u32(va)
            if v is None or v == 0 or (v & 0x80000000):
                continue
            tgt = BASE + v
            if not (0x401000 <= tgt < 0xF40000):
                continue
            if u32(tgt - 4) is not None:   # cheap sanity: readable target
                pass
            hint = u16(tgt)
            if hint is None:
                continue
            nm = read_cstr(tgt + 2, 128)
            if nm and 2 <= len(nm) <= 60 and all(32 <= ord(c) < 127 for c in nm):
                if nm not in seen:
                    seen.add(nm)
                    names.append((va, tgt, nm))
    out("  hint/name-like records = %d" % len(names))
    for va, tgt, nm in names:
        out("  hintname@0x%X -> 0x%X '%s'" % (va, tgt, nm))
    return names

# ---------------------------------------------------------------- D/E/G/F audio scans
AUDIOIMPORT_KW = ["playsound", "waveout", "wavein", "sndplay", "directsound", "midiout", "aux",
                  "mixer", "xinput", "directinput", "getasync", "getkeystate", "getkeyboard", "joy",
                  "winmm", "dsound", "dinput", "vorbis", "openal", "bink", "fmodex", "wave"]
SOUNDSTR_KW = ["wav", "snd", "sfx", "sound", "audio", "music", "bgm", "finale", "voice",
               ".ogg", ".mp3", "playsound", "loadsound", "soundmanager", "soundengine", "wave"]

def scan_sound_strings():
    out("===== D. SOUND-RELATED STRING HITS + XREFS =====")
    hits = {}
    cnt = 0
    for s in idautils.Strings():
        try: ss = str(s)
        except Exception: continue
        sl = ss.lower()
        for k in SOUNDSTR_KW:
            if k in sl:
                hits.setdefault(k, []).append((s.ea, ss))
                cnt += 1
                break
    out("  total sound-keyword strings = %d" % cnt)
    for k in SOUNDSTR_KW:
        lst = hits.get(k, [])
        out("  [kw:%s] %d hits" % (k, len(lst)))
        for ea, ss in lst[:60]:
            xr = list(idautils.XrefsTo(ea))
            xi = ""
            if xr:
                fns = []
                for x in xr[:6]:
                    fns.append("%s@0x%X" % (idc.get_func_name(x.frm) or "?", x.frm))
                xi = " xrefs=%d {%s}" % (len(xr), ", ".join(fns))
            out("    str@0x%X '%s'%s" % (ea, ss[:140], xi))
    return hits

def scan_finale():
    out("===== G. 'finale' STRINGS (BOSS death sound finale1/2.wav) =====")
    n = 0
    for s in idautils.Strings():
        try: ss = str(s)
        except Exception: continue
        if "finale" in ss.lower():
            ea = s.ea
            xr = list(idautils.XrefsTo(ea))
            out("  str@0x%X '%s' xrefs=%d" % (ea, ss[:150], len(xr)))
            for x in xr[:8]:
                out("    <- 0x%X %s" % (x.frm, idc.get_func_name(x.frm) or "?"))
            n += 1
    out("  finale string count = %d" % n)

def scan_import_audio_refs(imports):
    out("===== E. AUDIO/INPUT-RELATED STUB IMPORTS + XREFS =====")
    res = []
    for (dll, nm, hint, thunk_va, iat_rva, byord) in imports:
        nl = (nm or "").lower()
        if any(k in nl for k in AUDIOIMPORT_KW):
            xr = list(idautils.XrefsTo(thunk_va))
            out("  import '%s!%s' thunk@0x%X xrefs=%d" % (dll, nm, thunk_va, len(xr)))
            for x in xr[:12]:
                out("    <- 0x%X %s" % (x.frm, idc.get_func_name(x.frm) or "?"))
            res.append((dll, nm, thunk_va, xr))
    return res

def scan_api_name_strings():
    out("===== E2. API-name literals in strings (GetProcAddress-style usage) =====")
    apis = ["playsounda", "playsoundw", "playsound", "sndplaysound", "waveoutopen", "waveoutprepareheader",
            "waveoutwrite", "waveset", "directsoundcreate", "directsoundcreate8", "xinputgetstate",
            "xinputsetstate", "directinput8create", "directinputcreate", "loadlibrarya", "loadlibraryw",
            "getprocaddress", "virtualprotect", "virtualalloc", "createthread", "suspendthread"]
    hits = 0
    for s in idautils.Strings():
        try: ss = str(s)
        except Exception: continue
        sl = ss.lower()
        for a in apis:
            if sl == a or sl.startswith(a):
                ea = s.ea
                xr = list(idautils.XrefsTo(ea))
                out("  api-str@0x%X '%s' xrefs=%d" % (ea, ss[:80], len(xr)))
                for x in xr[:8]:
                    out("    <- 0x%X %s" % (x.frm, idc.get_func_name(x.frm) or "?"))
                hits += 1
                break
    out("  api-name string hits = %d" % hits)

def decompile_candidates(callers, tag):
    out("===== F. WRAPPER CANDIDATES (decompiled evidence, '%s'; cap=%d) =====" % (tag, len(callers)))
    ok = 0
    for ea in callers:
        nm = idc.get_func_name(ea) or ("sub_%X" % ea)
        try:
            f = ida_hexrays.decompile(ea)
        except Exception as e:
            out("  fn 0x%X %s : DECOMPILE FAIL %r" % (ea, nm, e))
            continue
        txt = str(f)
        tl = txt.lower()
        if any(k in tl for k in ["playsound", "waveout", "directsound", "xinput", "directinput",
                                 "wav", "sound", "sfx", "finale", "music", "bgm", "winmm", "dsound"]):
            lines_t = txt.split("\n")
            out("  ---- fn 0x%X %s ----" % (ea, nm))
            for ln in lines_t[:44]:
                out("    " + ln)
            ok += 1
    out("  wrapper-like decompiled = %d" % ok)

def main():
    out("### sa_import v2 run; idb input=%s" % ida_nalt.get_input_file_path())
    pe = parse_pe_from_file()
    dds = pe["dds"] if pe else None
    imports = []
    if dds and 1 in dds:
        rva, size = dds[1]
        imports = walk_imports(rva, size)
    out("---- import summary by DLL ----")
    dllmap = {}
    for (dll, nm, hint, thunk_va, iat_rva, byord) in imports:
        dllmap.setdefault(dll, []).append((nm, thunk_va))
    for dll, lst in dllmap.items():
        out("  DLL %s : %d func(s)" % (dll, len(lst)))
        for (nm, thunk_va) in lst:
            out("    %s thunk@0x%X" % (nm, thunk_va))
    out("  TOTAL imported symbols = %d" % len(imports))

    # .idata region archive
    idata_va = BASE + 0x598000
    out("===== ARCHIVE: .idata region (RVA 0x598000, 0x670 bytes) =====")
    ib = rd(idata_va, 0x670)
    if ib:
        for h in hexdump(ib):
            out("   " + h)
    else:
        out("  (.idata not readable)")
    # TLS callback note
    if dds and 6 in dds:
        rva, size = dds[6]
        out("===== TLS DD[6]: RVA=0x%X Size=0x%X VA=0x%X =====" % (rva, size, BASE + rva))
        tb = rd(BASE + rva, size)
        if tb:
            for i in range(0, size, 4):
                v = struct.unpack_from("<I", tb, i)[0] if i + 4 <= len(tb) else None
                if v:
                    out("  tls-callback[%d] = 0x%X (%s)" % (i // 4, v, idc.get_func_name(v) or "?"))
        out("  TLS raw:"); [out("   " + h) for h in hexdump(tb[:64])]

    dllc = scan_dllname_strings()
    scan_descriptors_heur(dllc)
    scan_hintnames()
    scan_finale()
    hitmap = scan_sound_strings()
    imp_refs = scan_import_audio_refs(imports) if imports else []
    scan_api_name_strings()

    callers = []
    for (dll, nm, tv, xr) in imp_refs:
        for x in xr:
            fn = idc.get_func_name(x.frm)
            if fn and x.frm not in callers:
                callers.append(x.frm)
    for k in hitmap:
        for (ea, ss) in hitmap[k]:
            for x in idautils.XrefsTo(ea):
                fn = idc.get_func_name(x.frm)
                if fn and x.frm not in callers:
                    callers.append(x.frm)
    out("  total caller candidates = %d" % len(callers))
    decompile_candidates(callers[:150], "audio/sound-ref callers")
    out("=== DONE ===")

try:
    import ida_ida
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