# -*- coding: utf-8 -*-
"""震屏参数来源: 技能函数 sub_1E25540 调用上下文 (强度/时间从哪读)"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_shake_param.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def decompile(fn, addr):
    w(f"===== {fn} (0x{addr:X}) =====")
    try:
        f = ida_funcs.get_func(addr)
        if f is None:
            w("  (no function)")
            return
        cf = ida_hexrays.decompile(f)
        w(str(cf) if cf else "  (decompile failed)")
    except Exception as e:
        w(f"  (error {e})")

w("########## A. 几个技能函数的 sub_1E25540 调用上下文 (汇编) ##########")
w("")
for caller, addr in [("sub_7120D0", 0x7121D6), ("sub_87AE90", 0x87B6F7),
                     ("sub_87AE90b", 0x87BD39), ("sub_214C350", 0x214C462),
                     ("sub_231BB80", 0x231C24F)]:
    w(f"--- {caller} @0x{addr:X} 前 20 条指令 ---")
    for ea in range(addr - 40, addr + 4):
        d = idc.GetDisasm(ea)
        if d:
            w(f"  0x{ea:08X}: {d}")
    w("")

w("")
w("########## B. 搜 SKL/shake/screen 字符串 ##########")
w("")
for kw in [b"shake", b"screen", b"shake_screen", b"shakescreen", b".skl", b"SKL"]:
    cnt = 0
    for seg in idautils.Segments():
        seg_bytes = ida_bytes.get_bytes(seg, idc.get_segm_end(seg) - seg)
        if not seg_bytes:
            continue
        start = 0
        while True:
            i = seg_bytes.find(kw, start)
            if i < 0:
                break
            cnt += 1
            if cnt <= 3:
                w(f"  '{kw.decode()}' @ 0x{seg+i:08X}")
            start = i + 1
    if cnt == 0:
        w(f"  '{kw.decode()}': 无")

log.close()
print("DONE")
