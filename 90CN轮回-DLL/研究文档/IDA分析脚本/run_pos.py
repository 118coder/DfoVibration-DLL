# -*- coding: utf-8 -*-
"""搜角色位置/朝向字段 (0x3EB8~0x3ED0) 的使用处"""
import idaapi, idautils, idc, ida_funcs, ida_bytes, ida_segment

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_pos.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

OFFS = [0x3EB8, 0x3EBC, 0x3EC0, 0x3EC4, 0x3EC8, 0x3ECC, 0x3ED0]

hits = {}
for s in idautils.Segments():
    seg = ida_segment.getseg(s)
    nm = ida_segment.get_segm_name(seg)
    if not nm or nm in ('.idata', '.impfix', '.naim', 'yagwkjhl', 'ugarftgf', '________'):
        continue
    ea = seg.start_ea
    while ea < seg.end_ea:
        try:
            insn = idaapi.insn_t()
            if idaapi.decode_insn(insn, ea) > 0:
                for i in range(2):
                    op = insn.ops[i]
                    if op.type == idaapi.o_displ and op.addr in OFFS:
                        f = ida_funcs.get_func(ea)
                        fn = ida_funcs.get_func_name(ea) if f else "?"
                        hits[(fn, ea)] = idc.GetDisasm(ea)
        except:
            pass
        ea += 1

for (fn, ea2), dis in sorted(hits.items()):
    w(f"  0x{ea2:X} in {fn}: {dis}")
w(f"  total={len(hits)}")

log.close()
print("DONE")
