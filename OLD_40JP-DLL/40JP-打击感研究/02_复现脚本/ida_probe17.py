# -*- coding: utf-8 -*-
"""IDA 探针 17：sub_495A70（HP 变更里调用，疑似伤害/评分显示）+ 4D4D40 入口。"""
import ida_auto, ida_funcs, ida_bytes, ida_hexrays, idc, idautils

ida_auto.auto_wait()
OUT = []
def P(*a):
    s = " ".join(str(x) for x in a); OUT.append(s); print(s)

for fa in (0x4D4D40, 0x4D49E0):
    f = ida_funcs.get_func(fa)
    P("### %08X entry=%s size=%s" % (fa, (ida_bytes.get_bytes(fa, 20) or b'').hex(' '),
      (f.end_ea - f.start_ea) if f else '?'))

P("")
P("### sub_495A70 本体")
try: P(str(ida_hexrays.decompile(0x495A70)))
except Exception as e: P("fail", e)

cs = sorted({x.frm for x in idautils.XrefsTo(0x495A70) if 0x401000 <= x.frm < 0x6C1000})
fs = sorted({(ida_funcs.get_func(c).start_ea if ida_funcs.get_func(c) else 0) for c in cs})
P("")
P("### sub_495A70 代码调用点=%d 函数=%d: %s" % (len(cs), len(fs), " ".join("%08X" % f for f in fs[:40])))

P("")
P("### sub_496010（广播 6/7 = 评分点来源）")
try: P(str(ida_hexrays.decompile(0x496010))[:5000])
except Exception as e: P("fail", e)

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_probe17.txt","w",encoding="utf-8").write("\n".join(OUT))
idc.qexit(0)
