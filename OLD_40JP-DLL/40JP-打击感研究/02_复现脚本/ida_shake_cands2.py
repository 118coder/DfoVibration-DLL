# -*- coding: utf-8 -*-
"""反编译「同时读 +0x128/+0x12C」的强候选，找技能震屏应用点。"""
import ida_auto, ida_funcs, ida_bytes, ida_hexrays, idc, idautils

ida_auto.auto_wait()
for fa in (0x56DDA0, 0x56DCB0, 0x56EC20, 0x481EA0, 0x431BB0, 0x42CC40, 0x48C8E0, 0x56BDF0):
    n = len(list(idautils.XrefsTo(fa)))
    f = ida_funcs.get_func(fa)
    print("=" * 72)
    print("### %08X xrefs=%d size=%s entry=%s" % (
        fa, n, (f.end_ea - f.start_ea) if f else '?',
        (ida_bytes.get_bytes(fa, 14) or b'').hex(' ')))
    try:
        print(str(ida_hexrays.decompile(fa))[:3000])
    except Exception as e:
        print("  decompile fail:", e)
