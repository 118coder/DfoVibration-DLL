# DfoVibration_OLD - SA-LOAD recon: DLL load / plugin mechanism reconnaissance
#  Questions:
#   1) plaintext scan ('.dll','dll','extend','us_ext','plugin','addon','module','patch',
#      'LoadLibrary','DNF.ini','.ini', ...) w/ xref context, filtered to code-called
#   2) import table: manual PE data-directory parse (idautils.Entries unreliable) -> LoadLibraryA/W
#   3) if LoadLibrary imported: all call sites (XrefsTo + raw FF15/FF25 scan), dir-scan correlation
#   4) EP 0x91E6FD / DllMain 0x4332B0 region check for extra module loading
#   5) verdict data for report
# usage: idat.exe -A -S"<this script>" -L<log> <copy.i64>
import idaapi, idc, idautils, ida_nalt, ida_segment, ida_bytes, ida_hexrays, ida_ida, ida_funcs
import os, traceback, struct, collections

OUT = os.environ.get("SA_LOAD_OUT", r"E:\LX\DfoVibration_OLD\数据分析结果\sa_load_result.txt")
lines = []

def out(s=""):
    lines.append(str(s))

def flush():
    # checkpoint: persist partial results so a hung process doesn't lose data
    try:
        with open(OUT, "w", encoding="utf-8", errors="replace") as f:
            f.write("\n".join(lines))
    except Exception:
        pass

MAXDECOMP_SIZE = 0x3000   # skip decompile of giant functions (decompile hang guard)

def safe(fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception as e:
        return "<ERR %r>" % e

def segname(ea):
    seg = ida_segment.getseg(ea)
    return safe(ida_segment.get_segm_name, seg) if seg else "?"

def isexec(ea):
    seg = ida_segment.getseg(ea)
    return bool(seg) and bool(seg.perm & 1)

def fname(ea):
    return idc.get_func_name(ea) or "?"

def hexb(b, n):
    return " ".join("%02X" % c for c in b[:n])

def read_cstr(ea, maxlen=128):
    b = ida_bytes.get_bytes(ea, maxlen)
    if not b:
        return None
    n = b.find(b"\x00")
    if n < 0:
        n = len(b)
    return bytes(b[:n]).decode("latin1", "replace")

IMAGEBASE = ida_ida.inf_get_min_ea()
MAXEA    = ida_ida.inf_get_max_ea()
STARTEA  = safe(ida_ida.inf_get_start_ea)
DLLMAIN  = 0x4332B0   # from task briefing
NORMEP   = 0x91E6FD   # nominal entry point

KWS = [
    ".dll", "extend", "us_ext", "plugin", "addon", "module", "patch",
    ".ini", "dnf.ini", "system.ini", "loadlibrary", "getprocaddress",
    "findfirstfile", "regquery", "kernel32", "npklist", "imagepacks",
    ".npk", "sethook", "virtualalloc", "getmodulehandle", "createthread",
]

def main():
    out("=== 0. INPUT ===")
    out("input=%s" % safe(ida_nalt.get_input_file_path))
    out("min_ea=0x%X max_ea=0x%X start_ea=0x%X (nominal EP=0x91E6FD, DllMain=0x4332B0)" % (
        IMAGEBASE, MAXEA, STARTEA))
    out("segments:")
    for s in idautils.Segments():
        seg = ida_segment.getseg(s)
        out("  seg 0x%X-0x%X perm=%d name=%s" % (seg.start_ea, seg.end_ea, seg.perm,
                                                 safe(ida_segment.get_segm_name, seg)))

    # ---------- 1. string scan ----------
    out("")
    out("=== 1. STRING SCAN (idautils.Strings, case-insensitive) ===")
    hits = collections.defaultdict(list)   # kw -> [(ea, text)]
    for s in idautils.Strings():
        ea = s.ea
        try:
            ss = str(s)
            if isinstance(ss, bytes):
                ss = ss.decode("latin1", "replace")
        except Exception:
            continue
        low = ss.lower()
        for kw in KWS:
            if kw in low:
                hits[kw].append((ea, ss))
    for kw in KWS:
        lst = hits[kw]
        out("")
        out("### kw='%s' total=%d" % (kw, len(lst)))
        for ea, ss in lst[:40]:
            xr = list(idautils.XrefsTo(ea))
            ex = [x for x in xr if isexec(x.frm)]
            out("  str@0x%X seg=%s execXref=%d allXref=%d '%s'" % (
                ea, segname(ea), len(ex), len(xr), ss[:120]))
            for x in ex[:6]:
                out("    exec-xref @0x%X %s type=%d" % (x.frm, fname(x.frm), x.type))
        if len(lst) > 40:
            out("  ... (%d more)" % (len(lst) - 40))
    flush()

    # ---------- 2. raw byte scan (whole image, incl. undef area / unicode) ----------
    out("")
    out("=== 2. RAW BYTE SCAN (whole image 0x%X..0x%X) ===" % (IMAGEBASE, MAXEA))
    full = ida_bytes.get_bytes(IMAGEBASE, MAXEA - IMAGEBASE)
    if full is None:
        out("cannot read whole image!")
    else:
        raws = [
            ("us_extend_dll", b"us_extend_dll"),
            ("us_extend_dll_uni", "us_extend_dll".encode("utf-16le")),
            ("us_ext", b"us_ext"),
            ("extend", b"extend"),
            ("extend_uni", "extend".encode("utf-16le")),
            (".dll", b".dll"),
            (".dll_uni", ".dll".encode("utf-16le")),
            ("DNF.ini", b"dnf.ini"),
            (".ini", b".ini"),
            ("LoadLibraryA", b"loadlibrarya"),
            ("LoadLibraryW", b"loadlibraryw"),
            ("GetProcAddress", b"getprocaddress"),
            ("FindFirstFileA", b"findfirstfilea"),
            ("FindFirstFileW", b"findfirstfilew"),
            ("RegQueryValueExA", b"regqueryvalueexa"),
            ("SetWindowsHookExA", b"setwindowshookexa"),
            ("SetWindowsHookExW", b"setwindowshookexw"),
            ("npklist", b"npklist"),
            ("ImagePacks2", b"imagepacks2"),
        ]
        for label, pat in raws:
            n = full.count(pat)
            offs = []
            start = 0
            while True:
                i = full.find(pat, start)
                if i < 0 or len(offs) >= 10:
                    break
                offs.append(i)
                start = i + 1
            out("")
            out("### raw '%s' hits=%d" % (label, n))
            for o in offs:
                ea = IMAGEBASE + o
                out("  off 0x%X (ea 0x%X) seg=%s exec=%d ctx=%s" % (
                    o, ea, segname(ea), int(isexec(ea)), hexb(full[o:o+16], 16)))
            if n > 10:
                out("  ... (%d more)" % (n - 10))
    flush()

    # ---------- 3. manual PE import parse ----------
    out("")
    out("=== 3. MANUAL PE IMPORT PARSE (raw exe file) ===")
    try:
        # DB image header is wiped by the packer (0xCC..0xFF), so parse the raw file.
        exe_cands = [os.environ.get("SA_LOAD_EXE", ""),
                     "F:\\A1\\LMA1S-release\\Client\\DNF.exe",
                     r"E:\LX\DfoVibration_OLD\work\DNF_OLD.exe"]
        fpath = None
        for c in exe_cands:
            if c and os.path.exists(c):
                fpath = c
                break
        if fpath is None:
            out("no raw exe file found; PE import parse skipped")
        else:
            with open(fpath, "rb") as f:
                data = f.read()
            out("parsing %s (%d bytes) db_imagebase=0x%X db_max=0x%X" % (
                fpath, len(data), IMAGEBASE, MAXEA))
            e_lfanew = struct.unpack("<I", data[0x3C:0x40])[0]
            sig = data[e_lfanew:e_lfanew + 4]
            out("e_lfanew=0x%X sig=%s" % (e_lfanew, sig))
            if sig == b"PE\x00\x00":
                nsec = struct.unpack("<H", data[e_lfanew + 4 + 2:e_lfanew + 4 + 4])[0]
                optsz = struct.unpack("<H", data[e_lfanew + 4 + 16:e_lfanew + 4 + 18])[0]
                opt = data[e_lfanew + 4 + 20:e_lfanew + 4 + 20 + optsz]
                magic = struct.unpack("<H", opt[0:2])[0]
                imagebase = struct.unpack("<I", opt[28:32])[0]
                ep_rva = struct.unpack("<I", opt[16:20])[0]
                import_rva, import_sz = struct.unpack("<II", opt[112:120])
                out("magic=0x%X imagebase=0x%X entrypoint_rva=0x%X nsec=%d" % (
                    magic, imagebase, ep_rva, nsec))
                out("import dir RVA=0x%X size=0x%X" % (import_rva, import_sz))
                secs = []
                sh = e_lfanew + 4 + 20 + optsz
                for i in range(nsec):
                    h = data[sh + i * 40:sh + i * 40 + 40]
                    name = bytes(h[0:8]).rstrip(b"\x00").decode("latin1", "replace")
                    vsz, va, rsz, p_off = struct.unpack("<IIII", h[8:24])
                    secs.append((name, va, vsz, p_off, rsz))
                out("sections: %s" % [s[0] for s in secs])
                def rva2off(rva):
                    for name, va, vsz, p_off, rsz in secs:
                        if va <= rva < va + max(vsz, rsz):
                            return p_off + (rva - va)
                    return None
                def rd(rva, n):
                    off = rva2off(rva)
                    if off is None:
                        return None
                    return data[off:off + n]
                def cstr(rva):
                    b = rd(rva, 256)
                    if b is None:
                        return None
                    n = b.find(b"\x00")
                    if n < 0:
                        n = len(b)
                    return bytes(b[:n]).decode("latin1", "replace")

                imports = []
                iat_map = {}
                allfuncs = collections.defaultdict(list)
                if import_rva:
                    p = import_rva
                    idx = 0
                    while True:
                        d = rd(p, 20)
                        if d is None or len(d) < 20:
                            out("import descriptor read fail @rva 0x%X" % p)
                            break
                        oft, timest, forw, name_rva, first_thunk = struct.unpack("<IIIII", d)
                        if name_rva == 0:
                            break
                        dllname = cstr(name_rva) or "?"
                        funcs = []
                        ft_rva = first_thunk if first_thunk else oft
                        ti = 0
                        while True:
                            if ti > 4096:            # thunk cap (malformed-table guard)
                                out("  thunk runaway @dll=%s, stop" % dllname)
                                break
                            tv = rd(ft_rva + ti * 4, 4)
                            if tv is None or len(tv) < 4:
                                break
                            t = struct.unpack("<I", tv)[0]
                            if t == 0:
                                break
                            if t & 0x80000000:
                                fnamex = "#%d" % (t & 0x7FFFFFFF)
                            else:
                                bn = rd(t, 2 + 128)
                                if bn is None:
                                    fnamex = "?rva%X" % t
                                else:
                                    hint = struct.unpack("<H", bn[0:2])[0]
                                    fnamex = bytes(bn[2:]).split(b"\x00")[0].decode("latin1", "replace")
                            iat_va = imagebase + ft_rva + ti * 4
                            funcs.append((fnamex, iat_va))
                            iat_map[iat_va] = "%s!%s" % (dllname, fnamex)
                            allfuncs[fnamex].append((dllname, iat_va))
                            ti += 1
                        imports.append((dllname, funcs))
                        out("  IMP dll=%-16s funcs=%d" % (dllname, len(funcs)))
                        p += 20
                        idx += 1
                        if idx > 512:
                            out("  descriptor runaway, stop")
                            break
                out("total imported dlls=%d total funcs=%d" % (
                    len(imports), sum(len(fs) for _, fs in imports)))
                for nm in ["LoadLibraryA", "LoadLibraryW", "LoadLibraryExA", "LoadLibraryExW",
                           "GetProcAddress", "FindFirstFileA", "FindFirstFileW", "FindNextFileA",
                           "FindNextFileW", "SetCurrentDirectoryA", "SetWindowsHookExA",
                           "SetWindowsHookExW", "RegOpenKeyExA", "RegOpenKeyExW",
                           "RegQueryValueExA", "RegQueryValueExW", "GetCommandLineA",
                           "GetCommandLineW", "GetStartupInfoA", "GetModuleHandleA",
                           "GetModuleHandleW", "CreateFileA", "CreateFileW", "WinExec",
                           "ShellExecuteA", "LoadResource", "CreateThread", "CreateRemoteThread",
                           "LoadIconA", "VirtualAlloc", "VirtualProtect",
                           "GetVersionExA", "GetModuleFileNameA", "GetModuleFileNameW"]:
                    if nm in allfuncs:
                        for dll, iat in allfuncs[nm]:
                            out("  IMPORT %s!%s  iat_va=0x%X" % (dll, nm, iat))
            else:
                out("sig mismatch: raw file also not a PE at 0x3C?")
        out("")
        out("--- 3b. parse DB .idata import table @0x998000 (packer-rebuilt imports) ---")
        dbg = ida_bytes.get_bytes(0x998000, 96)
        for row in range(0, 96, 16):
            chunk = dbg[row:row + 16]
            hx = " ".join("%02X" % c for c in chunk)
            asc = "".join(chr(c) if 32 <= c < 127 else "." for c in chunk)
            out("  0x%08X  %-48s  %s" % (0x998000 + row, hx, asc))
        p = 0x998000
        imports = []
        iat_map = {}
        allfuncs = collections.defaultdict(list)
        for di in range(256):
            d = ida_bytes.get_bytes(p + di * 20, 20)
            if d is None or len(d) < 20:
                out("  desc read fail @0x%X" % (p + di * 20))
                break
            oft, timest, forw, name_va, first_thunk = struct.unpack("<IIIII", d)
            if name_va == 0 or name_va < IMAGEBASE or name_va >= MAXEA:
                break
            dllname = read_cstr(name_va) or "?"
            funcs = []
            ft = first_thunk if first_thunk else oft
            ti = 0
            while ti < 4096:            # thunk cap
                tv = ida_bytes.get_bytes(ft + ti * 4, 4)
                if tv is None or len(tv) < 4:
                    break
                t = struct.unpack("<I", tv)[0]
                if t == 0:
                    break
                if t & 0x80000000:
                    fnm = "#%d" % (t & 0x7FFFFFFF)
                else:
                    nm = read_cstr(t) or "?addr%X" % t
                    fnm = nm
                iat_va = ft + ti * 4
                funcs.append((fnm, iat_va))
                iat_map[iat_va] = "%s!%s" % (dllname, fnm)
                allfuncs[fnm].append((dllname, iat_va))
                ti += 1
            imports.append((dllname, funcs))
            out("  DBIMP dll=%-16s funcs=%-4d first=%s" % (
                dllname, len(funcs), funcs[0][0] if funcs else "-"))
        out("db .idata imported dlls=%d total funcs=%d" % (
            len(imports), sum(len(f) for _, f in imports)))
        for nm in ["LoadLibraryA", "LoadLibraryW", "LoadLibraryExA", "LoadLibraryExW",
                   "GetProcAddress", "GetProcAddressW", "FindFirstFileA", "FindFirstFileW",
                   "FindNextFileA", "FindNextFileW", "SetCurrentDirectoryA",
                   "SetWindowsHookExA", "SetWindowsHookExW", "RegOpenKeyExA", "RegOpenKeyExW",
                   "RegQueryValueExA", "RegQueryValueExW", "GetCommandLineA",
                   "GetCommandLineW", "GetStartupInfoA", "GetModuleHandleA",
                   "GetModuleHandleW", "CreateFileA", "CreateFileW", "WinExec",
                   "ShellExecuteA", "CreateThread", "CreateRemoteThread",
                   "LoadIconA", "VirtualAlloc", "VirtualProtect",
                   "GetVersionExA", "GetModuleFileNameA", "GetModuleFileNameW"]:
            if nm in allfuncs:
                for dll, iat in allfuncs[nm]:
                    out("  IMPORT %s!%s  iat_va=0x%X" % (dll, nm, iat))
    except Exception as e:
        out("PE import parse crashed: %r" % e)
        out(traceback.format_exc())
    flush()

    # ---------- 4. code scan FF15/FF25 ----------
    out("")
    out("=== 4. CODE SCAN FF15(call dword)/FF25(jmp dword) over exec segs ===")
    sites = collections.defaultdict(list)  # target_va -> [(ea, instr)]
    for s in idautils.Segments():
        seg = ida_segment.getseg(s)
        if not (seg.perm & 1):
            continue
        b = ida_bytes.get_bytes(seg.start_ea, seg.end_ea - seg.start_ea)
        if b is None:
            continue
        for pat, label in ((b"\xff\x15", "CALL"), (b"\xff\x25", "JMP")):
            start = 0
            while True:
                i = b.find(pat, start)
                if i < 0:
                    break
                tgt = struct.unpack("<I", b[i + 2:i + 6])[0]
                ea = seg.start_ea + i
                sites[tgt].append((ea, label))
                start = i + 1
    out("ff15/ff25 total sites=%d unique targets=%d" % (
        sum(len(v) for v in sites.values()), len(sites)))
    top = sorted(sites.items(), key=lambda kv: len(kv[1]), reverse=True)[:40]
    for tgt, lst in top:
        nm = iat_map.get(tgt, "?")
        out("  target 0x%X used=%d %s first:0x%X %s" % (
            tgt, len(lst), nm, lst[0][0], lst[0][1]))
    flush()

    # ---------- 5. LoadLibrary call sites ----------
    out("")
    out("=== 5. LoadLibrary (and friends) call sites ===")
    ll_targets = []
    for nm in ["LoadLibraryA", "LoadLibraryW", "LoadLibraryExA", "LoadLibraryExW"]:
        if nm in allfuncs:
            for dll, iat in allfuncs[nm]:
                ll_targets.append((nm, iat))
    ff_targets = []
    for nm in ["FindFirstFileA", "FindFirstFileW"]:
        if nm in allfuncs:
            for dll, iat in allfuncs[nm]:
                ff_targets.append((nm, iat))
    gp_targets = []
    for nm in ["GetProcAddress"]:
        if nm in allfuncs:
            for dll, iat in allfuncs[nm]:
                gp_targets.append((nm, iat))

    def dump_sites(label, tlist, maxfunc=10):
        out("")
        out("### %s (IAT targets: %s)" % (label,
            ", ".join("%s@0x%X" % (nm, iat) for nm, iat in tlist)))
        # union of sites from ff15/ff25 scan + XrefsTo
        dd = collections.defaultdict(list)
        xr_map = collections.defaultdict(list)
        for nm, iat in tlist:
            sites2 = sites.get(iat, [])
            xrs = list(idautils.XrefsTo(iat))
            for (ea, instr) in sites2:
                dd[ea].append(instr)
            for x in xrs:
                if isexec(x.frm):
                    xr_map[x.frm].append(x.type)
        all_ea = sorted(set(dd) | set(xr_map))
        out("total call sites=%d" % len(all_ea))
        funcs_used = []
        for ea in all_ea:
            fn = ida_funcs.get_func(ea)
            fstart = fn.start_ea if fn else ea
            if fstart not in funcs_used:
                funcs_used.append(fstart)
            line = safe(idc.generate_disasm_line, ea, 0)
            out("  site @0x%X func=%s: %s" % (ea, fname(fstart), line))
        out("distinct funcs=%d: %s" % (len(funcs_used),
            ", ".join("0x%X %s" % (f, fname(f)) for f in funcs_used[:40])))
        # decompile first maxfunc funcs (size-capped to avoid hang on giants)
        done = 0
        for fst in funcs_used:
            if done >= maxfunc:
                break
            fn = ida_funcs.get_func(fst)
            fsz = (fn.size() if fn else 0)
            if fsz > MAXDECOMP_SIZE:
                out("  [skip decompile 0x%X %s size=0x%X > cap 0x%X]" % (fst, fname(fst), fsz, MAXDECOMP_SIZE))
                continue
            done += 1
            out("")
            out("--- pseudocode of func 0x%X %s (size=0x%X) ---" % (fst, fname(fst), fsz))
            try:
                cf = ida_hexrays.decompile(fst)
                txt = str(cf)
                tl = txt.split("\n")
                out("\n".join(tl[:90]))
                if len(tl) > 90:
                    out("... (%d more lines)" % (len(tl) - 90))
            except Exception as e:
                out("decompile failed: %r" % e)
            flush()
        return funcs_used

    sll = dump_sites("LoadLibrary*", ll_targets, maxfunc=6)
    sff = dump_sites("FindFirstFile*", ff_targets, maxfunc=2)
    sgp = dump_sites("GetProcAddress", gp_targets, maxfunc=2)
    flush()

    # correlation: functions with '.dll' string exec-xrefs vs LoadLibrary funcs
    out("")
    out("=== 6. CORRELATION: funcs using '.dll' strings vs funcs calling LoadLibrary/FindFirstFile ===")
    dllstr_funcs = set()
    for ea, ss in hits[".dll"]:
        for x in idautils.XrefsTo(ea):
            if isexec(x.frm):
                dllstr_funcs.add(ida_funcs.get_func(x.frm).start_ea if ida_funcs.get_func(x.frm) else x.frm)
    sll_set = set(sll)
    sff_set = set(sff)
    out("funcs w/ .dll-string-execref=%d; funcs calling LoadLibrary=%d; funcs calling FindFirstFile=%d" % (
        len(dllstr_funcs), len(sll_set), len(sff_set)))
    ov1 = sorted(dllstr_funcs & sll_set)
    ov2 = sorted(dllstr_funcs & sff_set)
    ov3 = sorted(sll_set & sff_set)
    out("overlap .dll-string ∩ LoadLibrary funcs=%d: %s" % (
        len(ov1), ", ".join("0x%X %s" % (f, fname(f)) for f in ov1[:20])))
    out("overlap .dll-string ∩ FindFirstFile funcs=%d: %s" % (
        len(ov2), ", ".join("0x%X %s" % (f, fname(f)) for f in ov2[:20])))
    out("overlap LoadLibrary ∩ FindFirstFile funcs=%d: %s" % (
        len(ov3), ", ".join("0x%X %s" % (f, fname(f)) for f in ov3[:20])))
    for f in ov3[:4]:
        out("")
        out("--- dir-scan candidate func 0x%X %s ---" % (f, fname(f)))
        try:
            cf = ida_hexrays.decompile(f)
            txt = str(cf)
            tl = txt.split("\n")
            out("\n".join(tl[:100]))
        except Exception as e:
            out("decompile failed: %r" % e)
        flush()

    # ---------- 7. EP / DllMain region disasm ----------
    out("")
    out("=== 7. EP (0x91E6FD) & DllMain (0x4332B0) REGIONS ===")

    def dump_region(label, start, nbytes):
        out("")
        out("--- %s @0x%X (first %d bytes of items) ---" % (label, start, nbytes))
        ea = start
        cnt = 0
        while ea < MAXEA and cnt < 200:
            line = safe(idc.generate_disasm_line, ea, 0)
            seg = segname(ea)
            out("  0x%08X [%s] %s" % (ea, seg, line))
            if line and ("retn" in line or "retf" in line) and cnt > 20:
                break
            nxt = idc.next_head(ea, MAXEA)
            if nxt == 0xFFFFFFFF or nxt <= ea:
                break
            ea = nxt
            cnt += 1
            if ea - start > nbytes:
                break

    dump_region("EP", NORMEP, 0x300)
    dump_region("DllMain", DLLMAIN, 0x300)

    out("")
    out("--- decompile DllMain 0x4332B0 ---")
    fn = ida_funcs.get_func(DLLMAIN)
    fsz = fn.size() if fn else 0
    out("[DllMain func size=0x%X]" % fsz)
    if fsz <= MAXDECOMP_SIZE:
        try:
            cf = ida_hexrays.decompile(DLLMAIN)
            txt = str(cf)
            tl = txt.split("\n")
            out("\n".join(tl[:80]))
        except Exception as e:
            out("decompile failed: %r" % e)
    else:
        out("[skip decompile DllMain > cap]")
    flush()
    out("")
    out("--- decompile EP 0x91E6FD ---")
    fn2 = ida_funcs.get_func(NORMEP)
    fsz2 = fn2.size() if fn2 else 0
    out("[EP func size=0x%X]" % fsz2)
    if fsz2 <= MAXDECOMP_SIZE:
        try:
            cf = ida_hexrays.decompile(NORMEP)
            txt = str(cf)
            tl = txt.split("\n")
            out("\n".join(tl[:80]))
        except Exception as e:
            out("decompile failed: %r" % e)
    else:
        out("[skip decompile EP > cap]")
    flush()

    # ---------- 8. misc: entries + version strings ----------
    out("")
    out("=== 8. idautils.Entries (4-tuple) ===")
    try:
        ents = list(idautils.Entries())
        out("entries_total=%d" % len(ents))
        for t in ents[:30]:
            tup = tuple(t)
            out("  entry %r" % (tup,))
    except Exception as e:
        out("Entries failed: %r" % e)
    for vk in ["LMA1S", "release", "DNF.exe", "Client"]:
        vhits = hits.get(vk.lower(), [])
        out("  version kw='%s' hits=%d" % (vk, len(vhits)))
        for ea, ss in vhits[:5]:
            out("    @0x%X '%s'" % (ea, ss[:100]))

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