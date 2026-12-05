# -*- coding: utf-8 -*-
"""Round 33d: 效果应用器定位
A. thunk 0x67BA36 的调用者（D3D 初始化真身）
B. 同函数读 disp 28h（anim+40 效果枚举）与 disp 20h（anim+32 RGBA）——渲染侧"shader 应用器"
"""
import ida_auto, ida_funcs, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

TEXT_LO, TEXT_HI = 0x401000, 0x6C1000

P("### A. thunk 0x67BA36 调用者")
for x in idautils.XrefsTo(0x67BA36):
    if TEXT_LO <= x.frm < TEXT_HI:
        f = ida_funcs.get_func(x.frm)
        P("  %08X in %s" % (x.frm, ('%08X' % f.start_ea) if f else '?'))

P("")
P("### B. 同函数读 +28h 与 +20h 的站点（效果+RGBA 双读，0x420000-0x460000 渲染区）")
cur = 0x420000
hits = {}
while cur < 0x460000:
    ln = (idc.generate_disasm_line(cur, 0) or '').strip()
    if '+28h]' in ln and ln.split()[0] in ('mov', 'cmp', 'movzx'):
        f = ida_funcs.get_func(cur)
        if f:
            has20 = False
            c3 = f.start_ea
            while c3 < f.end_ea:
                l3 = (idc.generate_disasm_line(c3, 0) or '')
                if '+20h]' in l3 and ('mov' in l3.split()[0] if l3 else False):
                    has20 = True
                    break
                c3 = idc.next_head(c3, f.end_ea)
                if c3 == idc.BADADDR:
                    break
            if has20:
                hits.setdefault(f.start_ea, []).append(cur)
    cur = idc.next_head(cur, 0x460000)
    if cur == idc.BADADDR:
        break
for fn, sites in hits.items():
    f = ida_funcs.get_func(fn)
    P("  函数 %08X (size %d, %d 处 +28h 读)" % (fn, f.end_ea - f.start_ea, len(sites)))

ida_auto.auto_wait()
idc.qexit(0)
