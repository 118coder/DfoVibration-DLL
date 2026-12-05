# -*- coding: utf-8 -*-
"""最终击杀穷举-震动路径: [shake screen] 词条 + 镜头震动系统 sub_1E25540/sub_1E25D20 调用者"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs, ida_bytes

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_final_kill2.txt"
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

w("########## A. 字符串搜索: shake / final / kill / finish / last ##########")
w("")
keywords = [b"shake", b"Shake", b"SHAKE", b"FINAL", b"KILL", b"FINISH", b"LAST", b"clear_dungeon", b"ClearDungeon"]
for kw in keywords:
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
            if len(found) > 30:
                break
        if len(found) > 30:
            break
    w(f"'{kw.decode()}': {len(found)} 处")
    for a in found[:30]:
        # 读前后 24 字节, 尝试提取可打印串
        b = ida_bytes.get_bytes(a - 4, 40) or b""
        s = "".join(chr(c) if 32 <= c < 127 else "." for c in b)
        xr = [x for x in idautils.XrefsTo(a)][:3]
        xrs = ", ".join(f"0x{x.frm:X}({idc.get_func_name(x.frm)})" for x in xr) if xr else "-"
        w(f"  0x{a:08X}: '{s}' xrefs=[{xrs}]")
    w("")

w("")
w("########## B. 镜头震动系统 ##########")
w("")
decompile("sub_1E25540 (case15 震动)", 0x1E25540)
w("")
w("--- sub_1E25540 调用者 ---")
cnt = {}
for xr in idautils.XrefsTo(0x1E25540):
    fn = idc.get_func_name(xr.frm)
    cnt[fn] = cnt.get(fn, 0) + 1
    w(f"  0x{xr.frm:08X} func={fn} : {idc.GetDisasm(xr.frm)}")
w(f"  (去重函数数: {len(cnt)})")
w("")
decompile("sub_1E25D20 (震动2, 6000/30)", 0x1E25D20)
w("")
w("--- sub_1E25D20 调用者 ---")
for xr in idautils.XrefsTo(0x1E25D20):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

w("")
w("########## C. 震动值来源 (flt_3654DD8 / 震动全局) ##########")
w("")
w("--- flt_3654DD8 xrefs ---")
for xr in idautils.XrefsTo(0x3654DD8):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
w("")
w("--- 读取 0x3654DD8 附近 12 个 float ---")
for i in range(12):
    v = idaapi.get_dword(0x3654DD8 + 4 * i)
    f = idaapi.get_float(0x3654DD8 + 4 * i)
    w(f"  0x{0x3654DD8 + 4*i:08X}: dword=0x{v:08X} float={f}")

log.close()
print("DONE")
