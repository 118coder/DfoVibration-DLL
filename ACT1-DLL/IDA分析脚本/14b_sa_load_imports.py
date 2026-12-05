# DfoVibration_OLD - SA-LOAD pass2: use IDA-resolved import names (DB .idata is packer-wiped 0xFF,
# but IDA named the import slots during load) + original import dir at 0xD1D000 + WinMain/TerSafe.
# usage: idat.exe -A -S"<this script>" -L<log> <copy.i64>
import idaapi, idc, idautils, ida_nalt, ida_segment, ida_bytes, ida_hexrays, ida_ida, ida_funcs, ida_name
import os, traceback, struct, collections

OUT = os.environ.get("SA_LOAD2_OUT", r"E:\LX\DfoVibration_OLD\数据分析结果\sa_load2_result.txt")
lines = []

def out(s=""):
    lines.append(str(s))

def flush():
    try:
        with open(OUT, "w", encoding="utf-8", errors="replace") as f:
            f.write("\n".join(lines))
    except Exception:
        pass

BAD = 0xFFFFFFFF
MAXDECOMP = 0x4000

def segname(ea):
    seg = ida_segment.getseg(ea)
    return safe(ida_segment.get_segm_name, seg) if seg else "?"

def safe(fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception as e:
        return "<ERR %r>" % e

def isexec(ea):
    seg = ida_segment.getseg(ea)
    return bool(seg) and bool(seg.perm & 1)

def fname(ea):
    return idc.get_func_name(ea) or "?"

def read_cstr(ea, maxlen=128):
    b = ida_bytes.get_bytes(ea, maxlen)
    if not b:
        return None
    n = b.find(b"\x00")
    if n < 0:
        n = len(b)
    return bytes(b[:n]).decode("latin1", "replace")

def dump_func(ea, label, nlines=70):
    fn = ida_funcs.get_func(ea)
    fsz = fn.size() if fn else 0
    out("")
    out("--- %s @0x%X %s (size=0x%X) ---" % (label, ea, fname(ea), fsz))
    if fsz > MAXDECOMP:
        out("  [skip decompile, too big]")
        flush()
        return
    try:
        cf = ida_hexrays.decompile(ea)
        tl = str(cf).split("\n")
        out("\n".join(tl[:nlines]))
        if len(tl) > nlines:
            out("... (%d more lines)" % (len(tl) - nlines))
    except Exception as e:
        out("decompile failed: %r" % e)
    flush()

API_LIST = ["LoadLibraryA", "LoadLibraryW", "LoadLibraryExA", "LoadLibraryExW",
            "GetProcAddress", "GetProcAddressW",
            "FindFirstFileA", "FindFirstFileW", "FindNextFileA", "FindNextFileW",
            "SetCurrentDirectoryA", "SetCurrentDirectoryW",
            "RegOpenKeyExA", "RegOpenKeyExW", "RegQueryValueExA", "RegQueryValueExW",
            "GetCommandLineA", "GetCommandLineW", "GetStartupInfoA",
            "GetModuleHandleA", "GetModuleHandleW",
            "CreateFileA", "CreateFileW", "WinExec", "ShellExecuteA", "ShellExecuteW",
            "CreateThread", "CreateRemoteThread", "LoadIconA",
            "VirtualAlloc", "VirtualProtect", "GetVersionExA",
            "GetModuleFileNameA", "GetModuleFileNameW",
            "SetWindowsHookExA", "SetWindowsHookExW",
            "GetProcAddress", "TerminateProcess", "WriteProcessMemory"]

def main():
    out("=== 0. INPUT ===")
    out("input=%s" % safe(ida_nalt.get_input_file_path))
    out("min_ea=0x%X max_ea=0x%X" % (ida_ida.inf_get_min_ea(), ida_ida.inf_get_max_ea()))

    out("")
    out("=== 1. ALL NAMED ITEMS IN PACKED IAT RANGE [0x998000,0x998670] ===")
    iat_names = {}
    cnt = 0
    for ea, nm in idautils.Names():
        if 0x998000 <= ea <= 0x998670:
            iat_names[ea] = nm
            cnt += 1
    out("named slots=%d" % cnt)
    for ea in sorted(iat_names):
        out("  IAT 0x%X -> %s" % (ea, iat_names[ea]))
    flush()

    out("")
    out("=== 2. API LOOKUP via ida_name (whole db) + XrefsTo ===")
    found = {}
    for nm in API_LIST:
        ea = safe(ida_name.get_name_ea, BAD, nm)
        if ea is not None and ea != BAD and ea != 0:
            found[nm] = ea
    for nm, ea in sorted(found.items()):
        xr = [x for x in idautils.XrefsTo(ea) if isexec(x.frm)]
        funcs = []
        for x in xr:
            fn = ida_funcs.get_func(x.frm)
            fs = fn.start_ea if fn else x.frm
            if fs not in funcs:
                funcs.append(fs)
        out("  %-20s IAT@0x%X  execXrefs=%d  funcs=%d %s" % (
            nm, ea, len(xr), len(funcs),
            ", ".join("0x%X %s" % (f, fname(f)) for f in funcs[:12])))
    flush()

    out("")
    out("=== 3. LoadLibrary call sites (XrefsTo + raw FF15/FF25 match) ===")
    # build FF15/FF25 site map again for exec segs (fast on already-analyzed db)
    sites = collections.defaultdict(list)
    for s in idautils.Segments():
        seg = ida_segment.getseg(s)
        if not (seg.perm & 1):
            continue
        b = ida_bytes.get_bytes(seg.start_ea, seg.end_ea - seg.start_ea)
        if b is None:
            continue
        for pat, label in ((b"\xff\x15", "CALL"), (b"\xff\x25", "JMP")):
            st = 0
            while True:
                i = b.find(pat, st)
                if i < 0:
                    break
                tgt = struct.unpack("<I", b[i + 2:i + 6])[0]
                sites[tgt].append((seg.start_ea + i, label))
                st = i + 1
    ll = [(nm, ea) for nm, ea in found.items() if nm.lower().startswith("loadlibrary")]
    ff = [(nm, ea) for nm, ea in found.items() if nm.lower().startswith("findfirstfile")]
    gp = [(nm, ea) for nm, ea in found.items() if nm.lower().startswith("getprocaddress")]
    all_sites = collections.defaultdict(list)
    for nm, ea in ll + ff + gp:
        for (cs, lab) in sites.get(ea, []):
            all_sites[cs].append("%s/%s" % (nm, lab))
        for x in idautils.XrefsTo(ea):
            if isexec(x.frm):
                all_sites[x.frm].append(nm + "/XREF")
    out("load-related call sites=%d" % len(all_sites))
    fmap = collections.defaultdict(list)
    for cs in sorted(all_sites):
        fn = ida_funcs.get_func(cs)
        fs = fn.start_ea if fn else cs
        fmap[fs].append(cs)
        line = safe(idc.generate_disasm_line, cs, 0)
        out("  site 0x%X [%s] %s" % (cs, ", ".join(all_sites[cs]), line))
    out("distinct caller funcs=%d" % len(fmap))
    for fs in sorted(fmap)[:40]:
        out("  caller 0x%X %s sites=%d" % (fs, fname(fs), len(fmap[fs])))
    flush()

    out("")
    out("=== 4. FIND-first-file callers (dir-scan candidates) ===")
    ff_sites = []
    for nm, ea in ff:
        for (cs, lab) in sites.get(ea, []):
            ff_sites.append((nm, cs))
        for x in idautils.XrefsTo(ea):
            if isexec(x.frm):
                ff_sites.append((nm, x.frm))
    out("findfirstfile call sites=%d" % len(ff_sites))
    ff_funcs = []
    for nm, cs in ff_sites:
        fn = ida_funcs.get_func(cs)
        fs = fn.start_ea if fn else cs
        if fs not in ff_funcs:
            ff_funcs.append(fs)
        out("  FFF site 0x%X (%s) func=0x%X %s" % (cs, nm, fs, fname(fs)))
    out("distinct FFF funcs=%d" % len(ff_funcs))
    flush()

    out("")
    out("=== 5. ORIGINAL IMPORT DIR @0xD1D000 (DB, RVA of raw file import dir = 0x91D000) ===")
    dbg = ida_bytes.get_bytes(0xD1D000, 128)
    for row in range(0, 128, 16):
        chunk = dbg[row:row + 16]
        hx = " ".join("%02X" % c for c in chunk)
        asc = "".join(chr(c) if 32 <= c < 127 else "." for c in chunk)
        out("  0x%08X  %-48s  %s" % (0xD1D000 + row, hx, asc))
    # try descriptor parse
    odlls = []
    p = 0xD1D000
    for di in range(512):
        d = ida_bytes.get_bytes(p + di * 20, 20)
        if d is None or len(d) < 20:
            break
        oft, timest, forw, name_va, first_thunk = struct.unpack("<IIIII", d)
        if name_va == 0 or name_va < 0x401000 or name_va >= 0xF3C000:
            break
        dn = read_cstr(name_va) or "?"
        funcs = 0
        ft = first_thunk if first_thunk else oft
        ti = 0
        while ti < 4096:
            tv = ida_bytes.get_bytes(ft + ti * 4, 4)
            if tv is None or len(tv) < 4:
                break
            t = struct.unpack("<I", tv)[0]
            if t == 0:
                break
            if not (t & 0x80000000):
                hint = ida_bytes.get_bytes(t, 2)
                nm = read_cstr(t + 2) or "?"
                out("    %s!%-28s ord?%d  IAT_slot=0x%X" % (dn, nm, 0, ft + ti * 4))
            ti += 1
            funcs += 1
        odlls.append((dn, funcs))
    out("orig import dlls=%d total funcs=%d" % (
        len(odlls), sum(f for _, f in odlls)))
    for dn, fc in odlls[:60]:
        out("  DLL=%-20s funcs=%d" % (dn, fc))
    flush()

    out("")
    out("=== 6. WinMain @_WinMain@16 ===")
    wm = safe(ida_name.get_name_ea, BAD, "_WinMain@16")
    out("winmain ea=0x%X" % wm)
    if wm and wm != BAD:
        dump_func(wm, "WinMain", 60)
        # disasm first items
        out("-- disasm --")
        ea = wm
        cnt = 0
        while ea and ea != BAD and cnt < 120:
            out("  0x%08X %s" % (ea, safe(idc.generate_disasm_line, ea, 0)))
            nxt = idc.next_head(ea, 0xF3C000)
            if nxt == BAD or nxt <= ea:
                break
            ea = nxt
            cnt += 1

    out("")
    out("=== 7. TerSafe loader sub_8C70A0 & d3d8 loader sub_940C0C ===")
    dump_func(0x8C70A0, "TerSafe loader", 50)
    dump_func(0x940C0C, "d3d8 loader", 40)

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