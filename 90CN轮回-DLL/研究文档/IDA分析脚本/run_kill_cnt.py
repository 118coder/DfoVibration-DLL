# -*- coding: utf-8 -*-
"""查 n2500[5747] (偏移 0x59CC) 的所有写入者, 澄清击杀 vs 释放技能"""
import idaapi, idautils, idc, ida_funcs, ida_bytes, ida_segment

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_kill_cnt.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("##### 写入 [reg+0x59CC] 的所有指令 #####")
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
        # inc/dec/add/sub/mov 等写内存指令的常见 opcode 首字节
        if m in (0x89, 0xC7, 0x83, 0x81, 0xFF, 0x01, 0x03, 0x29, 0x2B, 0x8D):
            try:
                insn = idaapi.insn_t()
                if idaapi.decode_insn(insn, ea) > 0:
                    for i in range(2):
                        op = insn.ops[i]
                        if op.type == idaapi.o_displ and op.addr == 0x59CC:
                            f = ida_funcs.get_func(ea)
                            fn = ida_funcs.get_func_name(ea) if f else "?"
                            hits[(fn, ea)] = idc.GetDisasm(ea)
            except:
                pass
        ea += 1

for (fn, ea2), dis in sorted(hits.items()):
    w(f"  0x{ea2:X} in {fn}: {dis}")
w(f"  total = {len(hits)}")

w("")
w("##### sub_19F4C10 (sub_1CA90A0 调用者) 反编译 #####")
try:
    f = ida_funcs.get_func(0x19F4C10)
    if f:
        cf = ida_hexrays.decompile(f)
        w(str(cf) if cf else "failed")
    else:
        w("  no func")
except Exception as e:
    w(f"  err {e}")

log.close()
print("DONE")
