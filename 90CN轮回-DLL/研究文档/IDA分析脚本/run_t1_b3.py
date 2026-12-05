# -*- coding: utf-8 -*-
"""任务1-批次3: 击杀类型判定 (sub_1CA90A0调用者 + 1E4xxxx伤害判定家族 + 状态字段)"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs, ida_bytes

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_t1_b3.txt"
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

w("########## A. sub_1CA90A0 (击杀包装) 调用者 ##########")
w("")
cnt = 0
for xr in idautils.XrefsTo(0x1CA90A0):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
    cnt += 1
    if cnt >= 40:
        break

w("")
w("########## B. 伤害判定家族 1E4xxxx (sub_1D1E9F0 内调用) ##########")
w("")
for fn, addr in [("sub_1E4B3D0", 0x1E4B3D0), ("sub_1E48060", 0x1E48060),
                 ("sub_1E44090", 0x1E44090), ("sub_1E44280", 0x1E44280),
                 ("sub_1E444A0", 0x1E444A0), ("sub_1E448F0", 0x1E448F0),
                 ("sub_1E4ACE0", 0x1E4ACE0), ("sub_1E4CC70", 0x1E4CC70),
                 ("sub_1EC96D0", 0x1EC96D0), ("sub_1E48530", 0x1E48530),
                 ("sub_1E485F0", 0x1E485F0)]:
    decompile(fn, addr)
    w("")

w("")
w("########## C. n3[3882] (偏移 15528) 写入者 ##########")
off = 15528
offbytes = off.to_bytes(4, "little")
hits = []
for seg in idautils.Segments():
    seg_bytes = ida_bytes.get_bytes(seg, idc.get_segm_end(seg) - seg)
    if not seg_bytes:
        continue
    for rm in range(0, 8):
        modrm = 0x80 | rm
        for opcode, kind in [(0xC7, "mov dword [r+off], imm"), (0x89, "mov [r+off], reg"),
                             (0xFF, "inc/dec [r+off]")]:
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

log.close()
print("DONE")
