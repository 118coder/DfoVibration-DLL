# -*- coding: utf-8 -*-
"""任务1-批次5: 击杀类型列表写入者 + sub_1CB7310 + 场景容器"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs, ida_bytes

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_t1_b5.txt"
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

w("########## A. sub_1CB7310 (击杀类型命中处理) ##########")
w("")
decompile("sub_1CB7310", 0x1CB7310)
w("")
w("--- xrefs of sub_1CB7310 ---")
for xr in idautils.XrefsTo(0x1CB7310):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

w("")
w("########## B. this+25128 (0x6228) 击杀类型列表写入者 ##########")
off = 0x6228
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

w("")
w("########## C. n2500 vtable+2608 (0xA30) 场景容器 ##########")
w("")
w("--- 反编译 1 个使用 +2608 的已知函数 (sub_1E2EB00 式) ---")
w("(sub_1E31C70: v7=*((*n2500)+2608)(n2500); v8=*(v7+12); 条件 v7==4 && v8==1)")
w("")
w("--- vtable+2608 的槽位: 找谁在 vtable 槽里 (搜索 0xA30 偏移的调用) ---")
# 在引用 n2500 的函数里搜 +0A30h 调用
seen = set()
for xr in idautils.XrefsTo(0x4294CE8):
    fn = idc.get_func_name(xr.frm)
    if fn in seen:
        continue
    seen.add(fn)
    f = ida_funcs.get_func(xr.frm)
    if f is None:
        continue
    for ea in range(f.start_ea, f.end_ea):
        d = idc.GetDisasm(ea)
        if "0A30h" in d:
            w(f"  0x{ea:08X} {fn}: {d}")

w("")
w("########## D. sub_1CF3A90 (伤害获取, sub_19F4C10 用) ##########")
w("")
decompile("sub_1CF3A90", 0x1CF3A90)
w("")
w("--- sub_1CF3A90 xrefs (前20) ---")
cnt = 0
for xr in idautils.XrefsTo(0x1CF3A90):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
    cnt += 1
    if cnt >= 20:
        break

log.close()
print("DONE")
