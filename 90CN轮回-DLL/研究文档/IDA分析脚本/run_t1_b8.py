# -*- coding: utf-8 -*-
"""任务1-批次8: sub_2C86E40 + 明文Kill字符串 + sub_1CEAD00语义确认"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs, ida_bytes

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_t1_b8.txt"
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

w("########## A. sub_2C86E40 / sub_4701C0 ##########")
w("")
decompile("sub_2C86E40", 0x2C86E40)
w("")
decompile("sub_4701C0", 0x4701C0)
w("")
w("--- sub_2C86E40 xrefs (前20) ---")
cnt = 0
for xr in idautils.XrefsTo(0x2C86E40):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
    cnt += 1
    if cnt >= 20:
        break

w("")
w("########## B. 明文 ASCII 搜索 Kill/Final/Last/Finish ##########")
w("")
for kw in [b"Kill", b"kill", b"FINAL", b"Final", b"LAST", b"Last", b"FINISH", b"Finish",
           b"finish_kill", b"lastKill", b"finalKill", b"killCount"]:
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
    if found:
        w(f"  '{kw.decode()}': {len(found)} 处")
        for ea in found[:8]:
            # 打印前后 16 字节
            ctx = ida_bytes.get_bytes(ea, 32)
            w(f"    0x{ea:08X}: {ctx.hex(' ') if ctx else ''}")
    else:
        w(f"  '{kw.decode()}': 无")

w("")
w("########## C. sub_1CEAD00 完整确认 + n2500+2608 语义 ##########")
w("")
decompile("sub_1CEAD00 (第三次确认)", 0x1CEAD00)
w("")
w("--- n2500+2608 调用点的 vtable 槽位 (0xA30): 确认是技能还是场景 ---")
# 检查 sub_5197F0 反编译开头
decompile("sub_5197F0 (+2608 用户)", 0x5197F0)

log.close()
print("DONE")
