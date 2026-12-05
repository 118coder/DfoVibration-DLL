# -*- coding: utf-8 -*-
import ida_auto, ida_funcs, ida_bytes, ida_hexrays, idc, idautils
ida_auto.auto_wait()
for fa in (0x424120,):
    n=len([x for x in idautils.XrefsTo(fa) if 0x401000<=x.frm<0x6C1000])
    f=ida_funcs.get_func(fa)
    print("### %08X codeXrefs=%d size=%s entry=%s"%(fa,n,(f.end_ea-f.start_ea) if f else '?',
          (ida_bytes.get_bytes(fa,16) or b'').hex(' ')))
    try: print(str(ida_hexrays.decompile(fa)))
    except Exception as e: print("fail",e)
    print("### callers:")
    for x in idautils.XrefsTo(fa):
        if 0x401000<=x.frm<0x6C1000:
            cf=ida_funcs.get_func(x.frm)
            print("   call@%08X func=%s"%(x.frm,("%08X"%cf.start_ea) if cf else '?'))
open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_424120.txt","w",encoding="utf-8").write("ok")
idc.qexit(0)
