# R23b: fixed immediate extraction (regex missed \s+ after push)
import idaapi, ida_lines, ida_funcs, idautils, idc, re
from collections import defaultdict

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_23b.log"
f = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    f.write(str(s) + "\n")

IMM_RE = re.compile(r"(?:push\s+|mov\s+\w+,\s*)(?:offset\s+)?(0x[0-9A-Fa-f]+|\d+)\s*$")

def prev_lines(ea, n=10):
    out = []
    cur = ea
    for _ in range(n):
        cur = idc.prev_head(cur)
        if cur == idaapi.BADADDR:
            break
        s = ida_lines.generate_disasm_line(cur, 0)
        if s:
            out.append(ida_lines.tag_remove(s).strip())
    return out

def extract_imms(lines, want=5):
    imms = []
    for t in reversed(lines):
        m = IMM_RE.search(t)
        if m:
            try:
                imms.append(int(m.group(1), 0))
            except ValueError:
                pass
        if len(imms) >= want:
            break
    return imms

idaapi.auto_wait()

w("#" * 80)
w("# 90US hit stop R23b: channel x key census (fixed regex)")
w("#" * 80)

w("")
w("## 1. channel reader sub_11CF460 call-site census")
chan_keys = defaultdict(lambda: defaultdict(int))
chan_funcs = defaultdict(set)
sites_total = 0
noparse = []
for x in idautils.CodeRefsTo(0x11CF460, 0):
    fn = ida_funcs.get_func(x)
    if not fn:
        continue
    sites_total += 1
    lines = prev_lines(x, 10)
    imms = extract_imms(lines)
    fname = idc.get_func_name(fn.start_ea)
    if imms:
        # nearest immediate to call is last-pushed arg (a2? a4?) - record tuple verbatim for manual mapping
        smalls = [i for i in imms if 0 <= i <= 15]
        ch = smalls[0] if smalls else -1
        key = next((i for i in imms if i > 15), None)
        chan_keys[ch][key if key is not None else -1] += 1
        chan_funcs[ch].add(fname)
    else:
        noparse.append((x, fname, lines))

w("  total call sites: %d (no-immediate: %d)" % (sites_total, len(noparse)))
for ch in sorted(chan_keys):
    keys = chan_keys[ch]
    w("")
    w("  channel-cand %d: %d sites, funcs=%d" % (ch, sum(keys.values()), len(chan_funcs[ch])))
    for k in sorted(keys):
        w("    key-cand %-8d : %d sites" % (k, keys[k]))
    fl = sorted(chan_funcs[ch])
    w("    funcs: %s" % ", ".join(fl[:14]) + (" ...(+%d)" % (len(fl) - 14) if len(fl) > 14 else ""))

w("")
w("## 2. raw dump of ALL reader sites (19 expected) for convention verification")
for x in sorted(idautils.CodeRefsTo(0x11CF460, 0)):
    fn = ida_funcs.get_func(x)
    if not fn:
        continue
    w("")
    w("  site 0x%x in %s" % (x, idc.get_func_name(fn.start_ea)))
    for t in prev_lines(x, 10):
        w("      %s" % t)

w("")
w("## 3. sentinel wrapper sub_1E5C180 key census (all sites)")
key_hist = defaultdict(int)
site_count = 0
noimm = 0
for x in idautils.CodeRefsTo(0x1E5C180, 0):
    site_count += 1
    lines = prev_lines(x, 8)
    imms = extract_imms(lines)
    if imms:
        key_hist[imms[0]] += 1
    else:
        noimm += 1
w("  total sentinel call sites: %d (no-immediate: %d)" % (site_count, noimm))
for k in sorted(key_hist):
    w("    key %-8d : %d sites" % (k, key_hist[k]))

f.close()
qexit(0)
