# -*- coding: utf-8 -*-
"""Round 26d: 收口动画速率链 —— 三个直接候选反编译
- sub_495310 调用者扫描失败（无直接 xref）→ 它本身就是虚槽实现体；
  扫虚表区哪些虚表把 495310 放在 +888 槽
- sub_4A0650 已知转发 vt+40（时钟暂停接口）或 sub_432F40；
  现在：反编译 sub_432F40（速率应用落点）+ 全文本扫 0x495310 引用
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

def dec(ea, tag, maxlen=6000):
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

# 哪些虚表 +888 槽 == 0x495310
P("### A. 全数据段扫描：哪些虚表 +888 槽填 0x495310")
seg_lo, seg_hi = 0x6CC000, 0x8F0000
ea = seg_lo
hits = 0
while ea < seg_hi and hits < 20:
    v = ida_bytes.get_dword(ea)
    if v == 0x495310:
        P("  虚表 %08X（+888 槽在此表首 = %08X − 888）" % (ea - 888, ea - 888))
        hits += 1
    ea += 4
P("  共 %d 张虚表" % hits)

dec(0x432F40, "B. sub_432F40 速率应用落点")

# 0x495310 全部代码引用（含 mov reg, offset）
P("")
P("### C. 0x495310 全引用扫描")
for x in idautils.XrefsTo(0x495310):
    P("  xref from %08X (type %d)" % (x.frm, x.type))

ida_auto.auto_wait()
idc.qexit(0)
