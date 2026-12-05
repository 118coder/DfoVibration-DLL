# -*- coding: utf-8 -*-
"""Round 18: 硬直/僵值生效点 + 重量修正链
A. sub_509C90 调用者（[hit recovery] 容器基址 = creature+? 验证）
B. disp 18Ch/190h（+396/+400）共读站点扫描 —— hit recovery 战斗期生效点
C. disp 8118h/8150h（creature+33048/33104）读写站点 —— 击退/落点修正的其他读者
D. disp 7CB4h（32652）lea 站点 —— 容器嵌入偏移验证
E. [stuck resistance]（sub_4F6790 内）存储字段 + 战斗读者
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

def scan_disp(disp_hex, tag, limit=25):
    P("")
    P("### %s（disp %s）站点" % (tag, disp_hex))
    cur = TEXT_LO
    cnt = 0
    while cur < TEXT_HI and cnt < limit:
        ln = idc.generate_disasm_line(cur, 0) or ''
        if disp_hex + 'h]' in ln or disp_hex.lower() + 'h]' in ln:
            f2 = ida_funcs.get_func(cur)
            if f2:
                P("  %08X in %08X  %s" % (cur, f2.start_ea, ln.strip()[:80]))
                cnt += 1
        cur = idc.next_head(cur, TEXT_HI)
        if cur == idc.BADADDR:
            break
    P("  共 %d 处" % cnt)

P("### A. sub_509C90 调用者（容器基址来源）")
for x in idautils.XrefsTo(0x509C90):
    f2 = ida_funcs.get_func(x.frm)
    if f2:
        P("  %08X in %08X" % (x.frm, f2.start_ea))

scan_disp('18C', "B. +396 读者（hit recovery min）")
scan_disp('190', "B2. +400 读者（hit recovery max）")
scan_disp('8118', "C. creature+33048（击退距离修正）")
scan_disp('8150', "C2. creature+33104（落点高度修正）")
scan_disp('7CB4', "D. +32652 lea（容器嵌入候选）")

ida_auto.auto_wait()
idc.qexit(0)
