# -*- coding: utf-8 -*-
"""第九轮: 最终击杀路径确认 (case15 调用链 + 击杀容器 + n2500[5747] 写入)"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs, ida_bytes

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_final_cfc0i.txt"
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

w("########## A. case15 调用链 ##########")
w("")
decompile("sub_19F1590 (sub_1D30270 thunk)", 0x19F1590)
w("")
w("--- sub_19F1590 调用者 ---")
for xr in idautils.XrefsTo(0x19F1590):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

w("")
w("########## B. 击杀容器 (sub_136B340 死亡路径) ##########")
w("")
w("--- sub_136B340 调用者 ---")
for xr in idautils.XrefsTo(0x136B340):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
w("")
decompile("sub_136B030 (sub_136B340 前置判定)", 0x136B030)

w("")
w("########## C. 事件7 (sub_1DD97D0) 取值 ##########")
w("")
decompile("sub_17B5430 (事件7 取值)", 0x17B5430)
w("")
w("--- n2500+3180 容器谁在用: 找 vtable+0xC6C 调用 ---")
for xr in idautils.XrefsTo(0x4294CE8):
    fn = idc.get_func_name(xr.frm)
    if fn not in ("sub_1DD97D0",):
        continue
    f = ida_funcs.get_func(xr.frm)
    if f is None:
        continue
    for ea in range(f.start_ea, f.end_ea):
        d = idc.GetDisasm(ea)
        if "0C6Ch" in d:
            w(f"  0x{ea:08X} {fn}: {d}")

w("")
w("########## D. n2500[5747] (offset 0x59CC) 写入者 ##########")
off = 0x59CC
offbytes = off.to_bytes(4, "little")
hits = []
for seg in idautils.Segments():
    seg_bytes = ida_bytes.get_bytes(seg, idc.get_segm_end(seg) - seg)
    if not seg_bytes:
        continue
    for rm in range(0, 8):
        modrm = 0x80 | rm
        for opcode, kind in [(0xC7, "mov dword [r+off], imm"), (0x89, "mov [r+off], reg"),
                             (0xFF, "inc/dec [r+off]"), (0x01, "add [r+off], reg")]:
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
w("########## E. dword_39A6EE8 阈值表内容 ##########")
for i in range(3):
    v = idaapi.get_dword(0x39A6EE8 + 4 * i)
    w(f"  dword_39A6EE8[{i}] = {v}")
w("--- dword_39A6EE8 xrefs ---")
for xr in idautils.XrefsTo(0x39A6EE8):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

log.close()
print("DONE")
