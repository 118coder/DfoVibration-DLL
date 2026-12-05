# -*- coding: utf-8 -*-
"""hit stop 课题第一轮 IDA 批处理：
1) 打击感相关字符串/标签的 xref 定位（谁在引用 → 解析器/使用者函数）
2) 命中主处理器 sub_4D71B0 / HIT 判定 sub_4E5B50 / 表现壳 sub_4E5DC0 全文反编译
输出全部走 print（落 -L 日志）。"""
import ida_auto, idautils, ida_funcs, ida_bytes, idc
import ida_hexrays

ida_auto.auto_wait()

def hdr(s):
    print("")
    print("=" * 78)
    print("### " + s)
    print("=" * 78)

TARGETS = {
    0x6FAAE8: "tag [stuck]",
    0x6FACDC: "tag [stuck resistance]",
    0x6FC2B4: "tag [stuck prob increase]",
    0x6FC900: "tag [stuckbonus on damage]",
    0x6FAC1C: "tag [hit recovery]",
    0x6F9E10: "tag [HIT_RECOVERY]",
    0x6F9F08: "tag [ACTIVESTATUS_TOLERANCE_STUCK]",
    0x6FC24C: "tag [hit info]",
    0x6FC258: "tag [hit down]",
    0x6FC264: "tag [hit horizon]",
    0x6FC274: "tag [hit lift up]",
    0x6FC298: "tag [hit wav]",
    0x6FC2E4: "tag [damage reaction]",
    0x6FC2CC: "tag [critical hit]",
    0x6FCCB8: "tag [weapon hit info]",
    0x6CAF74: "tag [DELAY]",
    0x6FC048: "tag [shake screen]",
    0x6FBFB8: "tag [stop]",
    0x73AD04: "tag [onAttack-slow]",
    0x6F9B48: "res CriticalHit.ani",
    0x73CB6C: "str SHAKE_WAVE",
}

for va, label in TARGETS.items():
    hdr("xrefs to %08X (%s)" % (va, label))
    sites = []
    for xr in idautils.XrefsTo(va):
        sites.append(xr.frm)
    if not sites:
        print("  (no xrefs)")
        continue
    funcs = {}
    for s in sorted(set(sites)):
        f = ida_funcs.get_func(s)
        fs = f.start_ea if f else 0
        funcs.setdefault(fs, []).append(s)
    for fs, ss in funcs.items():
        if fs:
            f = ida_funcs.get_func(fs)
            print("  func %08X..%08X (%d refs here: %s)" % (
                fs, f.end_ea, len(ss), ", ".join("%08X" % x for x in ss)))
        else:
            print("  (no func) refs: %s" % ", ".join("%08X" % x for x in ss))

def dec(ea, label):
    hdr("DECOMPILE %08X (%s)" % (ea, label))
    try:
        cf = ida_hexrays.decompile(ea)
        if cf is None:
            print("  (decompile returned None)")
            return
        print(str(cf))
    except Exception as e:
        print("  DECOMP_FAIL: %s" % e)

dec(0x4D71B0, "命中主处理器 (1965B)")
dec(0x4E5B50, "HIT 判定")
dec(0x4E5DC0, "表现壳")

print("")
print("ALL_DONE")
idc.qexit(0)
