# -*- coding: utf-8 -*-
"""Round 33: Shader 系统定位
A. d3d8 导入函数全清单（CreateVertexShader/SetRenderState 等）
B. 着色器文件扩展名与字符串: shader/Shader/SHADER/.vso/.pso/.fx/.hlsl
C. [GRAPHIC EFFECT] 枚举消费点（.ani 帧+40 的渲染侧实现）
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

# A. d3d8 导入
import ida_nalt
nimps = ida_nalt.get_import_module_qty()
def d3d_cb(ea, name, ordn):
    P("    %08X %s" % (ea, name or ('ord#%d' % ordn)))
    return True
for i in range(nimps):
    nm = ida_nalt.get_import_module_name(i)
    if nm == "d3d8":
        P("### A. d3d8 导入函数")
        ida_nalt.enum_import_names(i, d3d_cb)

# B. shader 字符串
P("")
P("### B. shader 字符串簇")
for kw in (b"shader", b"Shader", b"SHADER", b".vso", b".pso", b".fx\x00", b"hlsl"):
    ea = 0x6C1000
    n = 0
    while ea < 0x8F0000 and n < 12:
        found = ida_bytes.find_bytes(kw, ea, flags=0)
        if found == idc.BADADDR or found >= 0x8F0000:
            break
        s = idc.get_strlit_contents(found, -1, 0)
        if s:
            P("  %08X: %s" % (found, s[:64]))
            n += 1
        ea = found + 1

# C. [GRAPHIC EFFECT] 消费点：找读取帧+40 枚举的渲染函数
P("")
P("### C. GRAPHIC EFFECT 相关字符串与 D3DBLEND 常量使用")
for kw in (b"DODGE", b"MONOCHROME", b"graphic effect", b"GRAPHIC"):
    ea = 0x6C1000
    n = 0
    while ea < 0x8F0000 and n < 10:
        found = ida_bytes.find_bytes(kw, ea, flags=0)
        if found == idc.BADADDR or found >= 0x8F0000:
            break
        s = idc.get_strlit_contents(found, -1, 0)
        if s:
            P("  %08X: %s" % (found, s[:56]))
            n += 1
        ea = found + 1

ida_auto.auto_wait()
idc.qexit(0)
