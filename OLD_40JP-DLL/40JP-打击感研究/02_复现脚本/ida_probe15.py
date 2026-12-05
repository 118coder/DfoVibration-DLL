# -*- coding: utf-8 -*-
"""IDA 探针 15：暴击/合击特效创建者的调用者 + [reg+0x3E4] 归属写入点。"""
import ida_auto, ida_funcs, ida_bytes, ida_hexrays, idc, idautils

ida_auto.auto_wait()
OUT = []
def P(*a):
    s = " ".join(str(x) for x in a); OUT.append(s); print(s)

def code_callers(fa):
    out = []
    for x in idautils.XrefsTo(fa):
        if 0x401000 <= x.frm < 0x6C1000:
            f = ida_funcs.get_func(x.frm)
            out.append((x.frm, f.start_ea if f else 0))
    return out

for label, fa in [("CritHit 0x4E85E0", 0x4E85E0), ("UnionHit 0x4E8770", 0x4E8770),
                  ("HitEffect 0x4E88A0", 0x4E88A0)]:
    cs = code_callers(fa)
    fs = sorted({f for _, f in cs})
    P("### %s 代码调用点=%d 函数=%d: %s" % (label, len(cs), len(fs), " ".join("%08X" % f for f in fs[:30])))
    for f in fs[:3]:
        ff = ida_funcs.get_func(f)
        P("   ===== caller %08X size=%s entry=%s =====" % (f, (ff.end_ea-ff.start_ea) if ff else '?',
          (ida_bytes.get_bytes(f, 12) or b'').hex(' ')))
        try: P(str(ida_hexrays.decompile(f))[:9000])
        except Exception as e: P("   fail", e)
    P("")

P("### [reg+0x3E4] 写入点（攻击者归属槽，ACT1 定案）")
lo, hi = 0x401000, 0x6C1000
TXT = ida_bytes.get_bytes(lo, hi - lo) or b""
disp = b'\xe4\x03\x00\x00'
st = 0; cnt = 0
while True:
    k = TXT.find(disp, st)
    if k < 0: break
    st = k + 1
    if k >= 2 and TXT[k-2] == 0x89:
        va = lo + k - 2
        f = ida_funcs.get_func(va)
        P("   %08X func=%s" % (va, ("%08X" % f.start_ea) if f else "?"))
        cnt += 1
        if cnt > 30: break

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_probe15.txt","w",encoding="utf-8").write("\n".join(OUT))
idc.qexit(0)
