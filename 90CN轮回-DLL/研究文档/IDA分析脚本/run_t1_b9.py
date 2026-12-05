# -*- coding: utf-8 -*-
"""任务1-批次9: 称号对象家族 (sub_1CB5430 xrefs + 1CE6xxx) + +4888容器填充者"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_t1_b9.txt"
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

def xrefs(addr, name, limit=40):
    w(f"--- xrefs of {name} ---")
    cnt = 0
    for xr in idautils.XrefsTo(addr):
        w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
        cnt += 1
        if cnt >= limit:
            break

w("########## A. sub_1CB5430 (称号对象 getter) ##########")
w("")
decompile("sub_1CB5430 (this+6282 getter)", 0x1CB5430)
w("")
xrefs(0x1CB5430, "sub_1CB5430")

w("")
w("########## B. 1CE6xxx 称号对象家族 ##########")
w("")
decompile("sub_1CE6430", 0x1CE6430)
w("")
decompile("sub_1CE64E0", 0x1CE64E0)
w("")
decompile("sub_1CE6500 (家族邻居)", 0x1CE6500)
w("")
decompile("sub_1CEAE20 (再确认)", 0x1CEAE20)

w("")
w("########## C. 称号对象 +4888 容器填充者搜索 (0x1318 = 4888) ##########")
w("")
# 4888 = 0x1318, 4892 = 0x131C
for off, desc in [(0x1318, "+4888 begin"), (0x131C, "+4892 end"), (0x1314, "+4884")]:
    offbytes = off.to_bytes(4, "little")
    hits = []
    for seg in idautils.Segments():
        seg_bytes = ida_bytes.get_bytes(seg, idc.get_segm_end(seg) - seg)
        if not seg_bytes:
            continue
        for rm in range(0, 8):
            modrm = 0x80 | rm
            for opcode, kind in [(0x89, "mov [r+off], reg"), (0xC7, "mov dword [r+off], imm")]:
                pat = bytes([opcode, modrm]) + offbytes
                start = 0
                while True:
                    i = seg_bytes.find(pat, start)
                    if i < 0:
                        break
                    hits.append((seg + i, kind))
                    start = i + 1
    w(f"--- {desc} (0x{off:X}) 共 {len(hits)} 处写 ---")
    for ea, kind in hits[:30]:
        w(f"  0x{ea:08X} func={idc.get_func_name(ea)} : {kind}")

log.close()
print("DONE")
