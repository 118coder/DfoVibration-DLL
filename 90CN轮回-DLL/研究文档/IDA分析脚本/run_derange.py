# -*- coding: utf-8 -*-
"""derange 技能 + [shake screen] 词条真相: 搜 derange 字符串 + 技能+2021 标志写入者"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs, ida_bytes

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_derange.txt"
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

w("########## A. 搜 'derange' / 'Derange' 字符串 ##########")
w("")
for kw in [b"derange", b"Derange", b"DERANGE"]:
    for seg in idautils.Segments():
        seg_bytes = ida_bytes.get_bytes(seg, idc.get_segm_end(seg) - seg)
        if not seg_bytes:
            continue
        start = 0
        while True:
            i = seg_bytes.find(kw, start)
            if i < 0:
                break
            ea = seg + i
            w(f"  '{kw.decode()}' @ 0x{ea:08X}")
            for xr in idautils.XrefsTo(ea):
                w(f"    xref 0x{xr.frm:08X} func={idc.get_func_name(xr.frm)}")
            start = i + 1

w("")
w("########## B. 技能对象 +2021 (0x7E5) 标志写入者 ##########")
w("")
off = 2021
offbytes = off.to_bytes(4, "little")
hits = []
for seg in idautils.Segments():
    seg_bytes = ida_bytes.get_bytes(seg, idc.get_segm_end(seg) - seg)
    if not seg_bytes:
        continue
    for rm in range(0, 8):
        modrm = 0x80 | rm
        for opcode, kind in [(0x88, "mov byte [r+off], reg"), (0xC6, "mov byte [r+off], imm")]:
            pat = bytes([opcode, modrm]) + offbytes
            start = 0
            while True:
                i = seg_bytes.find(pat, start)
                if i < 0:
                    break
                hits.append((seg + i, kind))
                start = i + 1
w(f"共 {len(hits)} 处:")
for ea, kind in hits[:40]:
    w(f"  0x{ea:08X} func={idc.get_func_name(ea)} : {kind}")

w("")
w("########## C. 读 +2021 标志的地方 (sub_1E21810 调用者) ##########")
w("")
for xr in idautils.XrefsTo(0x1E21810):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

log.close()
print("DONE")
