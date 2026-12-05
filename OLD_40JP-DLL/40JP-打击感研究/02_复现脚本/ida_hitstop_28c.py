# -*- coding: utf-8 -*-
"""Round 28c: 声音引擎核心
A. sub_65FA00 立即播放（音量/变调参数语义）
B. sub_65E320 TAG→资源查找
C. sub_65E8A0 延迟队列（声音延迟机制的实现）
D. sub_5078C0 [sound] 解析器
E. 导入表全清单（声音到底用什么 API）
F. 频率/变调特征扫描：引擎区含 'freq'/SetFrequency/比率乘法的播放函数
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

def dec(ea, tag, maxlen=8000):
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

dec(0x65FA00, "A. sub_65FA00 立即播放", maxlen=6000)
dec(0x65E320, "B. sub_65E320 TAG 查找", maxlen=5000)
dec(0x65E8A0, "C. sub_65E8A0 延迟队列", maxlen=5000)
dec(0x5078C0, "D. sub_5078C0 [sound] 解析器", maxlen=8000)

P("")
P("### E. 导入表 DLL 清单")
import ida_nalt
nimps = ida_nalt.get_import_module_qty()
for i in range(nimps):
    P("  模块: %s" % ida_nalt.get_import_module_name(i))

ida_auto.auto_wait()
idc.qexit(0)
