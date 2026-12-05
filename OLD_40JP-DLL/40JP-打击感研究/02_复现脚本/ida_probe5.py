# -*- coding: utf-8 -*-
"""IDA 探针 5：找镜头震动设置函数（+0x11C/+0x120 双写模式）+ 候选反编译。"""
import re
import ida_auto, ida_funcs, ida_bytes, ida_hexrays, idc, idautils

ida_auto.auto_wait()
OUT = []
def P(*a):
    s = " ".join(str(x) for x in a); OUT.append(s); print(s)

txt = ida_bytes.get_bytes(0x401000, 0x6C1000 - 0x401000) or b""
pats = [b'\x1c\x01\x00\x00', b'\x20\x01\x00\x00']
groups = {}
for p in pats:
    st = 0
    while True:
        k = txt.find(p, st)
        if k < 0: break
        st = k + 1
        if k >= 2 and txt[k-2] == 0x89 and txt[k-1] & 0xC0 == 0x80:  # mov [reg+disp32], reg
            va = 0x401000 + k - 2
            f = ida_funcs.get_func(va)
            if f:
                groups.setdefault(f.start_ea, set()).add(p)
P("### 同时写 +0x11C 与 +0x120 的函数（镜头震动 setter 候选）")
cands = [fs for fs, ps in groups.items() if len(ps) == 2]
for fs in sorted(cands):
    n = len(list(idautils.XrefsTo(fs)))
    P("   %08X xrefs=%d entry=%s" % (fs, n, ida_bytes.get_bytes(fs, 12).hex(' ')))

P("")
for fs in sorted(cands):
    P("  ================= func %08X =================" % fs)
    try: P(str(ida_hexrays.decompile(fs)))
    except Exception as e: P("  fail", e)
    P("")

P("### 0x668444 (48 处时长常量调用点) 反编译")
try: P(str(ida_hexrays.decompile(0x668444)))
except Exception as e: P("fail", e)

P("")
P("### 0x469DD0 (Shake1/2.ani) 头部反编译")
try: P(str(ida_hexrays.decompile(0x469DD0))[:6000])
except Exception as e: P("fail", e)

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_probe5.txt","w",encoding="utf-8").write("\n".join(OUT))
idc.qexit(0)
