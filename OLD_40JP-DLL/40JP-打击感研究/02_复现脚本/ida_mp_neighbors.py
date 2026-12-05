# -*- coding: utf-8 -*-
import ida_auto, ida_funcs, ida_bytes, ida_hexrays, idc, idautils
ida_auto.auto_wait()
for fa in (0x4D4D40, 0x4D4F90, 0x4D5170, 0x4D5650, 0x4D5900, 0x4D62D0, 0x4D6450, 0x4D6690, 0x4D6910, 0x4AFC80):
    f = ida_funcs.get_func(fa)
    print("="*72)
    print("### %08X size=%s entry=%s" % (fa, (f.end_ea-f.start_ea) if f else '?',
          (ida_bytes.get_bytes(fa,14) or b'').hex(' ')))
    try: print(str(ida_hexrays.decompile(fa))[:1500])
    except Exception as e: print("  fail", e)
idc.qexit(0)
