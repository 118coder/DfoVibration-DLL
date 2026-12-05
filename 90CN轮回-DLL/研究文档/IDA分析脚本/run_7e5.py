# -*- coding: utf-8 -*-
"""搜技能+2021(0x7E5) 词条标志写入者 (SKL 解析处?)"""
import idaapi, idautils, idc, ida_funcs, ida_bytes, ida_segment

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_7e5.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("##### 写 [reg+7E5h] 的指令 #####")
hits = {}
for s in idautils.Segments():
    seg = ida_segment.getseg(s)
    nm = ida_segment.get_segm_name(seg)
    if not nm or '.text' not in nm:
        continue
    ea = seg.start_ea
    while ea < seg.end_ea:
        m = ida_bytes.get_byte(ea)
        if m is None:
            ea += 1; continue
        if m in (0x89, 0xC7, 0x88, 0xC6, 0x80, 0x83, 0x81, 0xFF):
            try:
                insn = idaapi.insn_t()
                if idaapi.decode_insn(insn, ea) > 0:
                    for i in range(2):
                        op = insn.ops[i]
                        if op.type == idaapi.o_displ and op.addr == 0x7E5:
                            f = ida_funcs.get_func(ea)
                            fn = ida_funcs.get_func_name(ea) if f else "?"
                            hits[(fn, ea)] = idc.GetDisasm(ea)
            except:
                pass
        ea += 1

for (fn, ea2), dis in sorted(hits.items()):
    w(f"  0x{ea2:X} in {fn}: {dis}")
w(f"  total={len(hits)}")

w("")
w("##### sub_1E21810 反编译 (+2021 读取) #####")
try:
    f = ida_funcs.get_func(0x1E21810)
    if f:
        cf = ida_hexrays.decompile(f)
        w(str(cf) if cf else "  failed")
    else:
        w("  no func")
except Exception as e:
    w(f"  err {e}")

log.close()
print("DONE")
