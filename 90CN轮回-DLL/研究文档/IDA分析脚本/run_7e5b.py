# -*- coding: utf-8 -*-
"""查 +2021(0x7E5) 写入者: 反汇编 sub_1E25760 + 搜索所有 7E5h 引用"""
import idaapi, idautils, idc, ida_funcs, ida_bytes, ida_segment

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_7e5b.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("##### 1. sub_1E25760 内 7E5h 指令 #####")
f = ida_funcs.get_func(0x1E25760)
if f:
    ea = f.start_ea
    while ea < f.end_ea:
        d = idc.GetDisasm(ea)
        if d and '7E5h' in d:
            w(f"  0x{ea:X}: {d}")
        ea = idaapi.next_head(ea, f.end_ea)

w("")
w("##### 2. 主代码段搜 7E5h disp32 写入 #####")
hits = {}
for s in idautils.Segments():
    seg = ida_segment.getseg(s)
    nm = ida_segment.get_segm_name(seg)
    if not nm or nm in ('.idata', '.impfix', '.naim', 'yagwkjhl', 'ugarftgf'):
        continue
    ea = seg.start_ea
    while ea < seg.end_ea - 8:
        if ida_bytes.get_byte(ea) == 0xE5 and ida_bytes.get_byte(ea+1) == 0x07 \
           and ida_bytes.get_byte(ea+2) == 0 and ida_bytes.get_byte(ea+3) == 0:
            if ea > seg.start_ea:
                modrm = ida_bytes.get_byte(ea - 1)
                if (modrm & 0xC0) == 0x80:
                    f2 = ida_funcs.get_func(ea)
                    fn2 = ida_funcs.get_func_name(ea) if f2 else "?"
                    hits[(fn2, ea - 1)] = idc.GetDisasm(ea - 1)
        ea += 1

for (fn2, ea2), dis in sorted(hits.items()):
    w(f"  0x{ea2:X} in {fn2}: {dis}")
w(f"  total={len(hits)}")

log.close()
print("DONE")
