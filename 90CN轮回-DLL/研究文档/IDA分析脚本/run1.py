import ida_auto
import ida_ua
import ida_nalt
import ida_funcs
import idautils
import idc
import sys

LOG = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_log.txt"

def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")

ida_auto.auto_wait()

log("=== IDA RUN 1 ===")
log("ImageBase: 0x%X" % ida_nalt.get_imagebase())

n_funcs = 0
for f in idautils.Functions():
    n_funcs += 1
log("Total functions: %d" % n_funcs)

def get_segments():
    segs = []
    for s in idautils.Segments():
        segs.append((s, idc.get_segm_end(s)))
    return segs

segs = get_segments()
log("Segments:")
for a, b in segs:
    log("  0x%08X - 0x%08X" % (a, b))

# Find mov-immediate constants per function; look for 15/10/1/26 combos
from collections import Counter

candidates = []
scan_start = 0
scan_end = 0
for a, b in segs:
    if idc.get_segm_name(a) and 'impfix' not in idc.get_segm_name(a):
        scan_end = b

# iterate functions
count = 0
for f in idautils.Functions():
    count += 1
    if count % 20000 == 0:
        log("scanned %d functions..." % count)
    imms = set()
    has_pool = False
    for ea in idautils.FuncItems(f):
        insn = ida_ua.decode_insn(ea)
        if not insn:
            continue
        if insn.itype in (ida_ua.NN_mov, ida_ua.NN_movzx, ida_ua.NN_lea):
            pass
        # collect immediates from all ops
        for op in insn.ops:
            if op.type == ida_ua.o_imm:
                v = op.value
                if 0 <= v <= 200:
                    imms.add(v)
            elif op.type == ida_ua.o_displ and op.addr != 0xFFFFFFFF:
                pass
    if imms:
        has_all = ({15, 10, 1} <= imms)
        has_26 = 26 in imms
        if has_all or (has_26 and imms & {15, 10, 1}):
            candidates.append((f, sorted(imms), idc.get_func_name(f)))
    # don't break; scan all

log("=== CANDIDATE FUNCTIONS (contain 15,10,1 or 26+15/10/1) ===")
for ea, imms, name in candidates:
    log("0x%08X imms=%s %s" % (ea, imms, name))
log("Total candidates: %d" % len(candidates))

# Save the database for later runs
idc.save_database("", 0)
log("Database saved.")
