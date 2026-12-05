# -*- coding: utf-8 -*-
"""搜相机震屏字段 +1952(0x7A0)/+1956(0x7A4) 所有写入者 (第四条震屏路径?)"""
import idaapi, idautils, idc, ida_funcs, ida_bytes, ida_segment

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_7a0.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

SKIP = ('.idata', '.impfix', '.naim', 'yagwkjhl', 'ugarftgf', '________')

def dump_writes(off, label):
    w(f"########## 写 [reg+0x{off:X}] {label} ##########")
    hits = {}
    for s in idautils.Segments():
        seg = ida_segment.getseg(s)
        nm = ida_segment.get_segm_name(seg)
        if not nm or nm in SKIP:
            continue
        ea = seg.start_ea
        while ea < seg.end_ea:
            m = ida_bytes.get_byte(ea)
            if m is None:
                ea += 1; continue
            # mov/movss/movsd 等写内存 + disp32 的常见 opcode
            if m in (0x89, 0xC7, 0x88, 0xC6, 0x8D, 0xF3):
                try:
                    insn = idaapi.insn_t()
                    if idaapi.decode_insn(insn, ea) > 0:
                        # 只有带 F3 前缀的才是 movss, 这里 F3 前缀会被 decode 到 insn.prefix
                        for i in range(2):
                            op = insn.ops[i]
                            if op.type == idaapi.o_displ and op.addr == off:
                                # 写入方向: 目标操作数有位移 (dbl 或 wr)
                                if op.dtype == idaapi.dt_byte or op.dtype == idaapi.dt_dword or op.dtype == idaapi.dt_float or op.dtype == idaapi.dt_double:
                                    if insn.ops[0].type == idaapi.o_displ or insn.ops[1].type == idaapi.o_displ:
                                        f = ida_funcs.get_func(ea)
                                        fn = ida_funcs.get_func_name(ea) if f else "?"
                                        hits[(fn, ea)] = idc.GetDisasm(ea)
                except:
                    pass
            ea += 1
    for (fn, ea2), dis in sorted(hits.items()):
        w(f"  0x{ea2:X} in {fn}: {dis}")
    w(f"  total={len(hits)}")

dump_writes(0x7A0, "相机震屏强度 1952")
w("")
dump_writes(0x7A4, "相机震屏时间 1956")

log.close()
print("DONE")
