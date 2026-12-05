# -*- coding: utf-8 -*-
"""
定位评分系统基址 0x4189A88 (偏移 0x110) 与 人物属性基址 0x04294CE8
输出 xrefs、调用者、周边数据, 用于 1.3 版评分震动扩展
"""
import idaapi, idautils, idc, ida_nalt

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_score_130.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 1.3 版评分系统 + 人物属性 基址分析 ===")
w("时间: 静默批处理")
w("")

BASE_SCORE = 0x04189A88
BASE_PROP   = 0x04294CE8

for tag, ea in [("评分系统基址", BASE_SCORE), ("人物属性基址", BASE_PROP)]:
    w("#" * 70)
    w(f"[{tag}] 0x{ea:X}")
    w("#" * 70)
    name = idc.get_name(ea)
    w(f"name: {name}")
    seg = idaapi.getseg(ea)
    if seg:
        w(f"segment: {seg.name}  0x{seg.start_ea:X}-0x{seg.end_ea:X}")
    # 内容
    for off in range(0, 0x40, 4):
        v = idc.get_wide_dword(ea + off)
        w(f"  +{off:02X} (0x{ea+off:X}): 0x{v:08X}")
    w("")
    # 指向它的引用 (谁引用了这个地址)
    w("-- 直接引用 (dref/cref) --")
    cnt = 0
    for xref in idautils.XrefsTo(ea):
        w(f"  0x{xref.frm:08X} type={xref.type}")
        cnt += 1
        if cnt >= 30:
            w("  ... (截断)")
            break
    w(f"  total xrefs: {cnt}")
    w("")
    # 如果这是指针, 看它指向什么
    ptr = idc.get_wide_dword(ea)
    w(f"-- 内容为指针 0x{ptr:X}, 指向处开头 16 字节 --")
    for off in range(0, 0x10, 4):
        v = idc.get_wide_dword(ptr + off) if idaapi.is_loaded(ptr + off) else 0
        w(f"  +{off:02X}: 0x{v:08X}")
    w("")
    # 偏移 0x110 分析(评分)
    if tag.startswith("评分"):
        w("-- 评分偏移 0x110 内容 --")
        p110 = ea + 0x110
        if idaapi.is_loaded(p110):
            v = idc.get_wide_dword(p110)
            w(f"  0x{p110:X}: 0x{v:08X}")
            if v and idaapi.is_loaded(v):
                w(f"  指向字符串/结构:")
                for off in range(0, 0x20, 4):
                    w(f"    +{off:02X}: 0x{idc.get_wide_dword(v+off):08X}")
    w("")
    w("")

log.close()
print("DONE ->", OUT)
