# -*- coding: utf-8 -*-
"""Round 32o: CNRDParticle 物理更新（0x52Axxx 族三候选）"""
import ida_auto, ida_hexrays, idc
ida_auto.auto_wait()
def dec(ea, tag, maxlen=10000):
    print("")
    print("### DECOMPILE %08X (%s)" % (ea, tag))
    print("=" * 60)
    try:
        print(str(ida_hexrays.decompile(ea))[:maxlen])
    except Exception as e:
        print("  failed: %r" % e)
dec(0x52A4D0, "A. 0x52A4D0 (vt+8)")
dec(0x52A1F0, "B. 0x52A1F0 (vt+20)")
dec(0x529E00, "C. 0x529E00 (vt+72)")
ida_auto.auto_wait()
idc.qexit(0)
