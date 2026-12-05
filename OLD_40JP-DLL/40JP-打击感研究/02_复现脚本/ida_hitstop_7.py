# -*- coding: utf-8 -*-
"""hit stop 课题第七轮（最终收口）：
反编译冻结清单中的小型/关键函数，判定攻击者侧冻结（卡肉）与全局暂停：
  0x4D9840(88B 命中簇内冻+解冻) 0x444B60 0x444C60 0x45ED10(冻结协调器?)
  0x4903D0 0x4973B0 0x52A270 0x57A330 0x5F6650 0x53FB90(血溅)
"""
import ida_auto, idc
import ida_hexrays

ida_auto.auto_wait()

def hdr(s):
    print("")
    print("=" * 78)
    print("### " + s)
    print("=" * 78)

def dec(ea, label):
    hdr("DECOMPILE %08X (%s)" % (ea, label))
    try:
        cf = ida_hexrays.decompile(ea)
        print(str(cf) if cf else "(None)")
    except Exception as e:
        print("  DECOMP_FAIL: %s" % e)

for ea, lb in [
    (0x4D9840, "88B 命中簇内 freeze+unfreeze —— 攻击者侧卡肉候选"),
    (0x444B60, "116B 引擎层冻结"),
    (0x444C60, "507B 引擎层冻结/解冻"),
    (0x45ED10, "111B 冻结协调器(2冻2解+2个vt+228)"),
    (0x4903D0, "54B 冻结/解冻"),
    (0x4973B0, "261B 冻结/解冻"),
    (0x52A270, "45B 技能区冻结/解冻"),
    (0x57A330, "11B 微型冻结"),
    (0x5F6650, "39B 技能区冻结/解冻"),
    (0x53FB90, "血溅（case 0x13 尾）"),
]:
    dec(ea, lb)

print("")
print("ALL_DONE")
idc.qexit(0)
