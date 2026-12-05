# -*- coding: utf-8 -*-
"""40JP 伤害数字咽喉猎杀 第八轮：字形取用者反查全部数字渲染器。

第七轮定案：sub_4D7960 = 图字数字生成器（sprintf "%d" → 每位调
sub_418DD0(font, 字符-0x30+palette) 取字形精灵 → 5 帧弹出动画 → 池化注册）。
但其 9 个直接调用者全在 UI 街区 → 战斗世界空间的数字另有入口（虚调用或兄弟函数）。

本轮：
  A. sub_418DD0(取字形) 全部调用者函数 → 检查谁含「字符-0x30」拆位模式 → 数字渲染器全集；
  B. 数据段搜 DWORD 0x004D7960（虚表槽位引用）；
  C. dump 9 个直接调用者的头部（识别身份，尤其 0x4471E0/0x5FD7C0）。
"""
import struct
import ida_auto, ida_funcs, idautils, idc, ida_bytes, ida_segment

ida_auto.auto_wait()
LO, HI = 0x401000, 0x6C1000

def func_of(ea):
    f = ida_funcs.get_func(ea)
    return f.start_ea if f else None

def head(ea, label, n=32):
    print("\n===== HEAD %s @ %08X =====" % (label, ea))
    fs = func_of(ea)
    if fs is None:
        print("  (not in a function)"); return
    f = ida_funcs.get_func(fs)
    print("  bounds %08X..%08X size=%d" % (f.start_ea, f.end_ea, f.end_ea - f.start_ea))
    h, k = f.start_ea, 0
    while h < f.end_ea and k < n:
        print("  %08X  %s" % (h, idc.generate_disasm_line(h, 0)))
        h = idc.next_head(h, f.end_ea)
        k += 1

# ---- A. sub_418DD0 调用者 → 拆位模式检测 ----
print("##### A. sub_418DD0(取字形) 调用者拆位检测")
callers = {}
for x in idautils.XrefsTo(0x00418DD0):
    if not (LO <= x.frm < HI):
        continue
    fs = func_of(x.frm)
    if fs:
        callers.setdefault(fs, []).append(x.frm)
print("  调用者函数共 %d" % len(callers))
digit_renderers = []
for fs, sites in sorted(callers.items()):
    f = ida_funcs.get_func(fs)
    body = ida_bytes.get_bytes(f.start_ea, f.end_ea - f.start_ea) or b""
    # 含 -0x30 调整（2C/6D/83 系列与 30h 立即数组合）粗检：搜 30h 立即数出现 + movsx
    n_movsx = body.count(b"\x0F\xBF") + body.count(b"\x0F\xBE")   # movsx/movzx r32, r/m16/8
    has_30 = b"\x2D\x30" in body or b"\x83" in body and b"\x30" in body
    # 更直接：反汇编行文本里找 "-30h" 或 "sub ... 30h"
    hit30 = 0
    h = f.start_ea
    while h < f.end_ea:
        line = idc.generate_disasm_line(h, 0) or ""
        if "-30h" in line or "sub" in line and "30h" in line.replace("sub", ""):
            hit30 += 1
        h = idc.next_head(h, f.end_ea)
        if h == idc.BADADDR:
            break
    tag = ""
    if hit30 >= 1 and n_movsx >= 1:
        tag = " <<< 数字渲染器候选"
        digit_renderers.append(fs)
    print("  func %08X size=%-5d callsites=%-2d movsx=%-2d sub30=%-2d%s"
          % (fs, f.end_ea - f.start_ea, len(sites), n_movsx, hit30, tag))

print("\n  数字渲染器候选: %s" % " ".join("%08X" % f for f in digit_renderers))

# ---- B. 数据段搜 0x004D7960 ----
print("\n##### B. 数据段 DWORD 0x004D7960 引用")
needle = struct.pack("<I", 0x004D7960)
for seg in idautils.Segments():
    if seg < HI:
        continue
    seg_end = idc.get_segm_end(seg)
    data = ida_bytes.get_bytes(seg, seg_end - seg) or b""
    pos = 0
    while True:
        k = data.find(needle, pos)
        if k < 0:
            break
        pos = k + 1
        ea = seg + k
        nm = idc.get_name(ea)
        print("  @ %08X  (%s)" % (ea, nm or "unnamed"))

# ---- C. 直接调用者身份 ----
for ea in (0x004471E0, 0x00513E00, 0x005FC450, 0x005FD7C0, 0x00602090, 0x00621990):
    head(ea, "直接调用者", 26)

print("\nDONE")
idc.qexit(0)
