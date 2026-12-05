# -*- coding: utf-8 -*-
"""hit stop 课题第八轮（深挖）：
1) [hit recovery]/[stuck resistance]/[stuckbonus on damage] 解析器全文 → 落点字段
2) 技能区冻结使用者反编译（判定是否有"攻击者侧顿帧"）：5FB830 5FC900 5FD010 627BE0 62CDD0
3) 36KB 技能函数 0x57A980 内冻结点 0x57E3AF 上下文反汇编
4) 血溅 sub_53FB90（上轮截断）
5) .ani [DELAY] 解析器 sub_494680（动画帧结构）
"""
import ida_auto, idautils, ida_funcs, idc
import ida_hexrays

ida_auto.auto_wait()

def hdr(s):
    print("")
    print("=" * 78)
    print("### " + s)
    print("=" * 78)

def dec(ea, label, maxlines=400):
    hdr("DECOMPILE %08X (%s)" % (ea, label))
    try:
        cf = ida_hexrays.decompile(ea)
        if cf is None:
            print("(None)")
            return
        lines = str(cf).splitlines()
        for ln in lines[:maxlines]:
            print(ln)
        if len(lines) > maxlines:
            print("... (%d more lines truncated)" % (len(lines) - maxlines))
    except Exception as e:
        print("  DECOMP_FAIL: %s" % e)

def dis(ea, n, label):
    hdr("DISASM %08X (%s)" % (ea, label))
    cur = ea
    for _ in range(n):
        print("  %08X  %s" % (cur, idc.generate_disasm_line(cur, 0)))
        cur = idc.next_head(cur)

dec(0x4F6790, "属性解析器: [stuck resistance]@0x4F6E34 [hit recovery]@0x4F700B", 260)
dec(0x509C90, "解析器: [hit recovery]@0x50A1CF [stuckbonus on damage]@0x50A62D", 300)

for ea, lb in [
    (0x5FB830, "1450B 技能区冻结×2"),
    (0x5FC900, "330B 技能区冻结"),
    (0x5FD010, "708B 技能区冻结"),
    (0x627BE0, "81B 技能区冻结"),
    (0x62CDD0, "531B 技能区冻结"),
    (0x53FB90, "血溅 case 0x13 尾"),
    (0x494680, ".ani [DELAY] 解析器（动画帧结构）"),
]:
    dec(ea, lb)

hdr("36KB 技能函数 0x57A980 内冻结点 0x57E3AF 上下文")
dis(0x57E380, 40, "freeze site context")

print("")
print("ALL_DONE")
idc.qexit(0)
