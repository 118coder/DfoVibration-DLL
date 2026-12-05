# -*- coding: utf-8 -*-
"""第六轮: nkpi_key_unwrap 解密 + 评价文字 key 数据读取"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_final_cfc0f.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("########## nkpi_key_unwrap 与评价文字 key 数据 ##########")
w("")
ea = idc.get_name_ea_simple("nkpi_key_unwrap")
w(f"nkpi_key_unwrap = 0x{ea:X}")
w("--- nkpi_key_unwrap 反编译 ---")
try:
    f = ida_funcs.get_func(ea)
    if f:
        cf = ida_hexrays.decompile(f)
        w(str(cf) if cf else "  (decompile failed)")
except Exception as e:
    w(f"  (error {e})")

w("")
w("--- 评价文字 key 数据 (0x39A72A0 - 0x39A7460, 每 4 字节一个 dword) ---")
for addr in range(0x39A72A0, 0x39A7460, 4):
    d = idaapi.get_dword(addr)
    # 读取该地址指向的原始字节(若是指针)
    b = idaapi.get_bytes(addr, 16)
    hexs = b.hex() if b else ""
    w(f"  0x{addr:08X} = 0x{d:08X}  bytes={hexs}")

w("")
w("--- 数据段搜索明文 wchar 关键词 (CRITICAL/BREAK/AERIAL/FINAL/DODGE) ---")
import ida_bytes
for kw in [b"CRITICAL", b"BREAK", b"AERIAL", b"FINAL", b"DODGE", b"BACK", b"COMBO", b"PERFECT", b"GUARD", b"ARMOR", b"EVADE", b"EXCELLENT"]:
    found = []
    for seg in idautils.Segments():
        seg_bytes = ida_bytes.get_bytes(seg, idc.get_segm_end(seg) - seg)
        if not seg_bytes:
            continue
        start = 0
        while True:
            i = seg_bytes.find(kw, start)
            if i < 0:
                break
            found.append(seg + i)
            start = i + 1
    w(f"  '{kw.decode()}': {[hex(x) for x in found[:10]]}")

log.close()
print("DONE")
