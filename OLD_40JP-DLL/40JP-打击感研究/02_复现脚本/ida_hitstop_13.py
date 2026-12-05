# -*- coding: utf-8 -*-
"""Round 13: 镜头系统算法 —— 震动衰减/波形/缩放曲线
A. 0x424000-0x425500 函数清单（含大小与调用数）
B. 反编译：sub_424120（震动入口）、sub_424AB0（暴击震动）、sub_424530（缩放特写）、
   sub_424D80、sub_424270（血溅）、以及 A 中与震动/相机相关的邻函数
C. 找镜头对象全局：xrefs 找 0x424530 写的相机对象（+1168 倍率/+1180 焦点），再找逐帧更新器
D. [shake screen] 标签解析器（xrefs 到字符串）→ 震动参数语法
E. 暴击震动限流全局 0x79D0C4/0x79D0C8 的读者（逐帧衰减在哪）
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

TEXT_LO, TEXT_HI = 0x401000, 0x6C1000

def dec(ea, tag, maxlen=None):
    P("")
    P("### DECOMPILE %08X (%s)" % (ea, tag))
    P("=" * 60)
    try:
        cf = ida_hexrays.decompile(ea)
        s = str(cf)
        if maxlen and len(s) > maxlen:
            s = s[:maxlen] + "\n... [截断 %d 字符]" % (len(s) - maxlen)
        P(s)
    except Exception as e:
        P("  decompile failed: %r" % e)

# ---------- A. 镜头区函数清单 ----------
P("### A. 0x424000-0x425500 函数清单")
f = ida_funcs.get_next_func(0x423FFF)
while f and f.start_ea < 0x425500:
    n = len([x for x in idautils.XrefsTo(f.start_ea) if 0x401000 <= x.frm < 0x6C1000])
    P("  %08X  size=%-5d callers=%d" % (f.start_ea, f.end_ea - f.start_ea, n))
    f = ida_funcs.get_next_func(f.start_ea)

# ---------- B. 定点反编译 ----------
dec(0x424120, "震动入口（[shake screen] 目标，DLL 锚点[12]）")
dec(0x424AB0, "暴击震动（500,50，限流 1s）")
dec(0x424530, "缩放特写（1.5f/2.0f 变焦）")
dec(0x424D80, "HUD/评价联动震动？（426820 内调用）")
dec(0x424270, "血溅")

# ---------- C. 相机对象与更新器 ----------
P("")
P("### C. sub_424530 反汇编头部（找相机对象指针来源）")
cur = 0x424530
for _ in range(30):
    P("  %08X  %s" % (cur, idc.generate_disasm_line(cur, 0) or ''))
    cur = idc.next_head(cur, 0x424530 + 0x200)

# ---------- D. [shake screen] 标签 ----------
P("")
P("### D. [shake screen]@0x6FC048 与震动资源引用")
for x in idautils.XrefsTo(0x6FC048):
    f2 = ida_funcs.get_func(x.frm)
    P("    xref %08X in %s" % (x.frm, ('%08X' % f2.start_ea) if f2 else '?'))
    if f2:
        dec(f2.start_ea, "[shake screen] 解析器", maxlen=7000)

for sva, stag in ((0x6C794C, "Shake1.ani"), (0x6C792C, "Shake2.ani"),
                  (0x73CB6C, "SHAKE_WAVE"), (0x793F28, "CNWindShaker RTTI")):
    P("")
    P("### xrefs to %s @ %08X" % (stag, sva))
    for x in idautils.XrefsTo(sva):
        f2 = ida_funcs.get_func(x.frm)
        P("    %08X in %s" % (x.frm, ('%08X' % f2.start_ea) if f2 else '?'))

# ---------- E. 限流全局读者 ----------
P("")
P("### E. 0x79D0C4/0x79D0C8 读者")
for g in (0x79D0C4, 0x79D0C8):
    P("  --- xrefs to %08X ---" % g)
    for x in idautils.XrefsTo(g):
        f2 = ida_funcs.get_func(x.frm)
        P("    %08X in %s" % (x.frm, ('%08X' % f2.start_ea) if f2 else '?'))

idc.qexit(0)
