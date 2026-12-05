# -*- coding: utf-8 -*-
"""任务4-批次1: 移动 - 位置字段写入者 + 移动状态 + 速度读取同源"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs, ida_bytes

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_t4_b1.txt"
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

def binsearch(off, desc, opcodes=None):
    offbytes = off.to_bytes(4, "little")
    hits = []
    for seg in idautils.Segments():
        seg_bytes = ida_bytes.get_bytes(seg, idc.get_segm_end(seg) - seg)
        if not seg_bytes:
            continue
        for rm in range(0, 8):
            modrm = 0x80 | rm
            for opcode, kind in (opcodes or [(0x8B, "read"), (0x89, "write"), (0xC7, "movimm"), (0xFF, "inc")]):
                pat = bytes([opcode, modrm]) + offbytes
                start = 0
                while True:
                    i = seg_bytes.find(pat, start)
                    if i < 0:
                        break
                    hits.append((seg + i, kind))
                    start = i + 1
    w(f"--- {desc} (0x{off:X}) 共 {len(hits)} 处 ---")
    for ea, kind in hits[:40]:
        w(f"  0x{ea:08X} func={idc.get_func_name(ea)} : {kind}")
    return hits

w("########## A. 位置字段 n2500+16056/+16060 写入者 ##########")
w("")
binsearch(16056, "位置X(+16056) 写", [(0x89, "write"), (0xC7, "movimm")])
binsearch(16060, "位置Y(+16060) 写", [(0x89, "write"), (0xC7, "movimm")])

w("")
w("########## B. sub_1D52A00 / sub_1D52A10 调用者 ##########")
w("")
for addr, name in [(0x1D52A00, "sub_1D52A00"), (0x1D52A10, "sub_1D52A10")]:
    w(f"--- xrefs of {name} ---")
    cnt = 0
    for xr in idautils.XrefsTo(addr):
        w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
        cnt += 1
        if cnt >= 20:
            break

w("")
w("########## C. 移动速度 0x9A8 加密字段: 游戏内读取位置 (偏移 0x9A8) ##########")
w("")
binsearch(0x9A8, "n2500+0x9A8(移动速度)", [(0x8B, "read"), (0x89, "write")])

w("")
w("########## D. 城镇移动速度 0xC5C 读取 ##########")
w("")
binsearch(0xC5C, "n2500+0xC5C(城镇移速)", [(0x8B, "read"), (0x89, "write")])

w("")
w("########## E. sub_1DA1590 (帧tick 位置检测) 反编译 ##########")
w("")
decompile("sub_1DA1590", 0x1DA1590)

log.close()
print("DONE")
