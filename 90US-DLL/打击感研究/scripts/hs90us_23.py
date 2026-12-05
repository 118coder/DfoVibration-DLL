# R23: definitive channel x key census at sub_11CF460 (channel reader) + sentinel wrapper key census
import idaapi, ida_lines, ida_funcs, idautils, idc, re
from collections import defaultdict

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_23.log"
f = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    f.write(str(s) + "\n")

def prev_lines(ea, n=8):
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

def extract_imms(lines):
    # collect pushed/moved immediates nearest the call, in order
    imms = []
    for t in reversed(lines):  # nearest-first order
        m = re.search(r"(?:push|mov\s+\w+,\s*)(?:offset\s+)?(0x[0-9A-Fa-f]+|\d+)\s*$", t)
        if m:
            try:
                imms.append(int(m.group(1), 0))
            except ValueError:
                pass
        if len(imms) >= 4:
            break
    return imms

idaapi.auto_wait()

w("#" * 80)
w("# 90US hit stop R23: definitive channel x key census (channel reader sub_11CF460) + sentinel key census")
w("#" * 80)

w("")
w("## 1. channel reader sub_11CF460 call-site census")
chan_keys = defaultdict(lambda: defaultdict(int))  # chan -> key -> count
chan_funcs = defaultdict(set)
sites_total = 0
unparsed = 0
for x in idautils.CodeRefsTo(0x11CF460, 0):
    fn = ida_funcs.get_func(x)
    if not fn:
        continue
    sites_total += 1
    lines = prev_lines(x, 8)
    imms = extract_imms(lines)
    if len(imms) >= 2:
        # convention from R1: (this, channel, key?, mode) pushed right-to-left; imms nearest-first = [mode?, key?, channel?] order guess
        # record all small ints <= 15 seen, and all ints overall for manual mapping
        smalls = [i for i in imms if 0 <= i <= 15]
        fname = idc.get_func_name(fn.start_ea)
        if smalls:
            # nearest small int to call = channel per R1 (a2=channel); second = mode candidate
            ch = smalls[0]
            key = next((i for i in imms if i > 15 or i < 0), None)
            chan_keys[ch][key if key is not None else -1] += 1
            chan_funcs[ch].add(fname)
        else:
            unparsed += 1
    else:
        unparsed += 1

w("  total call sites: %d (unparsed/no-immediate: %d)" % (sites_total, unparsed))
for ch in sorted(chan_keys):
    keys = chan_keys[ch]
    w("")
    w("  channel %d: %d sites, functions=%d" % (ch, sum(keys.values()), len(chan_funcs[ch])))
    for k in sorted(keys):
        w("    key/imm %-8d : %d sites" % (k, keys[k]))
    fl = sorted(chan_funcs[ch])
    w("    funcs: %s" % ", ".join(fl[:12]) + (" ...(+%d)" % (len(fl) - 12) if len(fl) > 12 else ""))

w("")
w("## 2. raw dump of sample sites per channel (first 3 each, for convention verification)")
seen = defaultdict(int)
for x in sorted(idautils.CodeRefsTo(0x11CF460, 0)):
    fn = ida_funcs.get_func(x)
    if not fn:
        continue
    lines = prev_lines(x, 8)
    imms = extract_imms(lines)
    smalls = [i for i in imms if 0 <= i <= 15]
    if not smalls:
        continue
    ch = smalls[0]
    if seen[ch] < 3:
        seen[ch] += 1
        w("  [ch %d] site 0x%x in %s" % (ch, x, idc.get_func_name(fn.start_ea)))
        for t in lines:
            w("      %s" % t)

w("")
w("## 3. sentinel wrapper sub_1E5C180 key census (all sites)")
key_hist = defaultdict(int)
site_count = 0
for x in idautils.CodeRefsTo(0x1E5C180, 0):
    site_count += 1
    lines = prev_lines(x, 6)
    imms = extract_imms(lines)
    # key is the first argument (nearest push before call after this)
    if imms:
        key_hist[imms[0]] += 1
w("  total sentinel call sites: %d" % site_count)
for k in sorted(key_hist):
    w("    key %-8d : %d sites" % (k, key_hist[k]))

f.close()
qexit(0)
