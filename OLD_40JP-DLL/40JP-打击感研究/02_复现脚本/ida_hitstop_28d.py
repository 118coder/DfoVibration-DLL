# -*- coding: utf-8 -*-
"""Round 28d: 变调/随机化 + 声道启动 + 延迟队列打点器
A. DSOUND 与 fmod 的导入函数全清单
B. sub_65F4A0 声道启动（SetVolume/SetFrequency 参数注入点）
C. sub_65F8E0 抢断检查
D. 延迟队列打点器：读 mgr+640 链表的迭代者（声音延迟倒数）
E. 引擎区 rand 扫描（音效随机变调/随机选音是否存在）
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

def dec(ea, tag, maxlen=7000):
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

# A. DSOUND / fmod 导入函数
import ida_nalt
nimps = ida_nalt.get_import_module_qty()
def imp_cb(ea, name, ordn):
    P("    %08X %s" % (ea, name or ('ord#%d' % ordn)))
    return True
for i in range(nimps):
    nm = ida_nalt.get_import_module_name(i)
    if nm in ("DSOUND", "fmod"):
        P("")
        P("### A. %s 导入函数" % nm)
        ida_nalt.enum_import_names(i, imp_cb)

dec(0x65F4A0, "B. sub_65F4A0 声道启动", maxlen=8000)
dec(0x65F8E0, "C. sub_65F8E0 抢断检查", maxlen=4000)

# D. 队列打点器：谁调用 sub_65DBE0 的对偶（链表遍历）——找 mgr+640 的读者
P("")
P("### D. sub_65DBE0 调用者（队列插入点全景）")
for x in idautils.XrefsTo(0x65DBE0):
    if 0x401000 <= x.frm < 0x6C1000:
        f = ida_funcs.get_func(x.frm)
        P("  %08X in %s" % (x.frm, ('%08X' % f.start_ea) if f else '?'))

# E. 引擎区 rand 调用
P("")
P("### E. 声音引擎区 rand 调用（0x65E000-0x665000）")
cur = 0x65E000
while cur < 0x665000:
    ln = (idc.generate_disasm_line(cur, 0) or '').strip()
    if ln.startswith('call') and ('rand' in ln):
        f = ida_funcs.get_func(cur)
        P("  %08X in %s" % (cur, ('%08X' % f.start_ea) if f else '?'))
    cur = idc.next_head(cur, 0x665000)
    if cur == idc.BADADDR:
        break

ida_auto.auto_wait()
idc.qexit(0)
