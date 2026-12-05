# -*- coding: utf-8 -*-
"""IDA 探针 18：验证 40JP 0x470ED0 是否为伤害数字生成咽喉。"""
import ida_auto, ida_funcs, ida_bytes, ida_hexrays, idc, idautils

ida_auto.auto_wait()
OUT = []
def P(*a):
    s = " ".join(str(x) for x in a); OUT.append(s); print(s)

for fa in (0x470ED0, 0x4748D0, 0x4D2C50, 0x4E6DA0):
    f = ida_funcs.get_func(fa)
    P("### %08X is_func=%s start=%s size=%s entry=%s" % (
        fa, bool(f and f.start_ea == fa),
        ("%08X" % f.start_ea) if f else "-",
        (f.end_ea - f.start_ea) if f else '?',
        (ida_bytes.get_bytes(fa, 16) or b'').hex(' ')))

P("")
P("### 0x470ED0 反编译")
try: P(str(ida_hexrays.decompile(0x470ED0)))
except Exception as e: P("fail", e)

cs = sorted({x.frm for x in idautils.XrefsTo(0x470ED0) if 0x401000 <= x.frm < 0x6C1000})
fs = sorted({(ida_funcs.get_func(c).start_ea if ida_funcs.get_func(c) else 0) for c in cs})
P("")
P("### 0x470ED0 代码调用点=%d 函数=%d: %s" % (len(cs), len(fs), " ".join("%08X" % f for f in fs[:40])))

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_probe18.txt","w",encoding="utf-8").write("\n".join(OUT))
idc.qexit(0)
