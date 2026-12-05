# -*- coding: utf-8 -*-
"""搜朝向字段: 位置附近 (+3EC0/+3EC4/+3EC8/+3ECC) 的 movss 写入/读取"""
import idaapi, idautils, idc, ida_funcs, ida_bytes, ida_segment

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_angle.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

# 字节模式: movss [reg+disp32] = F3 0F 11 modrm disp32 ; movss xmm,[reg+disp32] = F3 0F 10 modrm disp32
# modrm: mod=10 (reg=任意), disp32 = 目标偏移
PATTERNS = {
    0x3EC0: b'\xC0\x3E\x00\x00',
    0x3EC4: b'\xC4\x3E\x00\x00',
    0x3EC8: b'\xC8\x3E\x00\x00',
    0x3ECC: b'\xCC\x3E\x00\x00',
}

hits = {}
for s in idautils.Segments():
    seg = ida_segment.getseg(s)
    nm = ida_segment.get_segm_name(seg)
    if not nm or nm in ('.idata', '.impfix', '.naim', 'yagwkjhl', 'ugarftgf', '________'):
        continue
    data = ida_bytes.get_bytes(seg.start_ea, seg.end_ea - seg.start_ea)
    if not data:
        continue
    for off, pat in PATTERNS.items():
        start = 0
        while True:
            idx = data.find(pat, start)
            if idx < 0:
                break
            ea = seg.start_ea + idx
            # 确认前面是 F3 0F 10/11 (movss)
            if idx >= 3 and data[idx-3] == 0xF3 and data[idx-2] == 0x0F and data[idx-1] in (0x10, 0x11):
                f = ida_funcs.get_func(ea)
                fn = ida_funcs.get_func_name(ea) if f else "?"
                hits[(fn, ea, off)] = idc.GetDisasm(ea - 3)
            start = idx + 4

for (fn, ea2, off), dis in sorted(hits.items()):
    w(f"  0x{ea2:X} (+0x{off:X}) in {fn}: {dis}")
w(f"  total={len(hits)}")

log.close()
print("DONE")
