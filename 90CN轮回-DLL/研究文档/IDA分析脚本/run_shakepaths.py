# -*- coding: utf-8 -*-
"""搜所有写相机震屏字段 +1952(0x7A0)/+1956(0x7A4) 的函数"""
import idaapi, idautils, idc, ida_funcs, ida_bytes, ida_segment

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_shakepaths.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

segs = []
for s in idautils.Segments():
    seg = ida_segment.getseg(s)
    segs.append((seg.start_ea, seg.end_ea, ida_segment.get_segm_name(seg)))
w(f"segments = {len(segs)}")
for st, en, nm in segs:
    w(f"  {nm}: 0x{st:X} - 0x{en:X}")

def dump_writes(off, label):
    w(f"########## 写 [reg+0x{off:X}] {label} ##########")
    hits = {}
    total = 0
    for (st, en, nm) in segs:
        if not nm or ('.text' not in nm and 'text' not in nm.lower()):
            continue
        ea = st
        while ea < en:
            m = ida_bytes.get_byte(ea)
            if m is None:
                ea += 1; continue
            if m == 0x89 or m == 0xC7:
                insn = idaapi.insn_t()
                try:
                    if idaapi.decode_insn(insn, ea) > 0:
                        for i in range(2):
                            op = insn.ops[i]
                            if op.type == idaapi.o_displ and op.addr == off:
                                f = ida_funcs.get_func(ea)
                                fn = ida_funcs.get_func_name(ea) if f else "?"
                                hits[(fn, ea)] = idc.GetDisasm(ea)
                                total += 1
                except:
                    pass
            ea += 1
    for (fn, ea2), dis in sorted(hits.items()):
        w(f"  0x{ea2:X} in {fn}: {dis}")
    w(f"  total = {total}")

dump_writes(0x7A0, "相机震屏强度")
w("")
dump_writes(0x7A4, "相机震屏时间")

log.close()
print("DONE")
