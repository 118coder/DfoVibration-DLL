# -*- coding: utf-8 -*-
"""反编译「高频调用」候选，挑镜头震动（__thiscall(this, a2, a3) 且把两参写入 this 相邻字段）。"""
import ida_auto, ida_funcs, ida_bytes, ida_hexrays, idc, idautils

ida_auto.auto_wait()
CANDS = [0x44A9A0, 0x691530, 0x428F30, 0x42AF90, 0x43BEE0, 0x43BCF0, 0x442E10,
         0x443370, 0x41B010, 0x457740, 0x4E9B10, 0x4BA9E0, 0x52EA60, 0x5144A0,
         0x41BFE0, 0x4600B0, 0x47EFD0, 0x4E2040, 0x428F30, 0x40BF00]
seen = set()
for fa in CANDS:
    if fa in seen:
        continue
    seen.add(fa)
    n = len(list(idautils.XrefsTo(fa)))
    f = ida_funcs.get_func(fa)
    print("=" * 72)
    print("### %08X xrefs=%d size=%s entry=%s" % (
        fa, n, (f.end_ea - f.start_ea) if f else '?',
        (ida_bytes.get_bytes(fa, 12) or b'').hex(' ')))
    try:
        print(str(ida_hexrays.decompile(fa))[:2600])
    except Exception as e:
        print("  decompile fail:", e)
