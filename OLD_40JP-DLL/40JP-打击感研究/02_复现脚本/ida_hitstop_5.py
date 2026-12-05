# -*- coding: utf-8 -*-
"""hit stop 课题第五轮：
1) 攻击者侧命中回调：ActiveObject 虚表 496..556 全槽 dump + 关键槽反编译
2) 碰撞段虚表发现（0x6CC7CC 之前的那段）：CRITHIT/UNIONHIT 槽偏移 + .text 调用点
3) 冻结细节：sub_4939E0(子对象冻结) sub_4A0680 vt+844/vt+684(被冻对象getter) vt+700
4) vt+244 sub_42A830、sub_53FB90(血溅)、sub_424270
"""
import struct
import ida_auto, idautils, ida_funcs, ida_bytes, ida_segment, idc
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

BASE = 0x6CC7CC

hdr("ActiveObject vtable slots 496..560")
for d in range(496, 564, 4):
    fn = ida_bytes.get_dword(BASE + d)
    print("  +%4d  %08X" % (d, fn))

for d in [500, 504, 508, 512, 516, 520, 524, 528, 532, 536, 540, 548, 556]:
    fn = ida_bytes.get_dword(BASE + d)
    dec(fn, "ActiveObject vt+%d" % d)

# ---- 碰撞段虚表发现：从 0x6CC7CC 向前找上一个 RTTI CO Locator ----
hdr("collision segment discovery (backward scan from %X)" % BASE)
seg = ida_segment.get_segm_by_name(".rdata")
buf = ida_bytes.get_bytes(seg.start_ea, seg.end_ea - seg.start_ea) or b""
base_off = BASE - seg.start_ea
collision_base = None
for back in range(4, 0x800, 4):
    off = base_off - back
    v = struct.unpack_from("<I", buf, off)[0]
    # CO Locator 指向 .rdata/.data 内且自身像个 locator（首 dword 偏移小）
    if seg.start_ea <= v < seg.end_ea:
        sig = struct.unpack_from("<I", buf, v - seg.start_ea)[0] if seg.start_ea <= v - seg.start_ea < len(buf) else -1
        if 0 <= sig < 0x10000:
            collision_base = BASE - back
            print("  candidate segment base %08X (locator ptr %08X at %08X)" % (collision_base, v, collision_base - 4))
            break
if collision_base:
    hdr("collision segment slot dump %08X..%08X" % (collision_base, BASE))
    hits = {}
    for d in range(0, BASE - collision_base, 4):
        fn = ida_bytes.get_dword(collision_base + d)
        if fn in (0x4E85E0, 0x4E8770, 0x4E88A0, 0x4E9760):
            hits[fn] = d
            print("  +%4d  %08X  <<--" % (d, fn))
    print("  offsets: " + ", ".join("%08X->+%d" % (k, v) for k, v in hits.items()))
    # CRITHIT 调用点扫描
    if 0x4E85E0 in hits:
        D = hits[0x4E85E0]
        hdr("call sites: call [reg+%Xh] (CRITHIT collision slot) in .text" % D)
        tseg = ida_segment.get_segm_by_name(".text")
        tb = ida_bytes.get_bytes(tseg.start_ea, tseg.end_ea - tseg.start_ea) or b""
        disp = struct.pack("<I", D)
        n = 0
        for off in range(0, len(tb) - 6):
            if tb[off] == 0xFF and 0x90 <= tb[off+1] <= 0x97 and tb[off+2:off+6] == disp:
                va = tseg.start_ea + off
                f = ida_funcs.get_func(va)
                print("  call %08X via [%s+%Xh] in func %s" % (va, ["eax","ecx","edx","ebx","esp","ebp","esi","edi"][tb[off+1]&7], D, ("%08X" % f.start_ea) if f else "(none)"))
                n += 1
        print("  total: %d" % n)

for ea, lb in [
    (0x4939E0, "子对象冻结/解冻"),
    (0x4A0680, "stuck 进入/退出伴随调用"),
    (0x42A830, "vt+244 取硬直时长"),
    (0x53FB90, "血溅（case 0x13 尾）"),
    (0x424270, "case 0x14 尾调用"),
]:
    dec(ea, lb)

hdr("vt+844 / vt+684 / vt+700 / vt+772 implementations")
for d in (844, 684, 700, 772):
    fn = ida_bytes.get_dword(BASE + d)
    print("-- vt+%d -> %08X" % (d, fn))
    try:
        cf = ida_hexrays.decompile(fn)
        print(str(cf) if cf else "(None)")
    except Exception as e:
        print("  DECOMP_FAIL: %s" % e)

print("")
print("ALL_DONE")
idc.qexit(0)
