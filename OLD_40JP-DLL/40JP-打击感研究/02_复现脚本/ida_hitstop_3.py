# -*- coding: utf-8 -*-
"""hit stop 课题第三轮：
1) 暴击特写双函数：sub_4920E0(1.5,1.5) / sub_424530(1.5f,100,150,...)
2) 硬直施加器 sub_49A320 (vt+228) / setState sub_4E7A80 (vt+560) / 剩余硬直 sub_42A840 (vt+248)
3) hit effect 二号路 sub_4E9760 (vt+644) / get state sub_4A1010 (vt+840)
4) 命中主处理器调用点扫描：.text 里 call [reg+0x1F0]（虚槽 496）
5) 关键全局 xref：dword_8F8528 / dword_79D0C4 / dword_79D0C8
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

for ea, lb in [
    (0x4920E0, "暴击时 (1.5,1.5) — HITEFF 内"),
    (0x424530, "玩家被暴击 (1.5f,100,150,x,y,z,1) — CRITHIT 内"),
    (0x49A320, "vt+228 硬直(stuck)施加器"),
    (0x4E7A80, "vt+560 setState"),
    (0x42A840, "vt+248 取剩余硬直时间"),
    (0x4E9760, "vt+644 hit effect 路径2"),
    (0x4A1010, "vt+840 get state"),
    (0x40BF00, "hit spark 前置门"),
]:
    dec(ea, lb)

# ---- hit master 调用点扫描：call [reg+0x1F0] ----
hdr("call sites: call [reg+1F0h] (hit master vt+496) in .text")
seg = ida_segment.get_segm_by_name(".text")
buf = ida_bytes.get_bytes(seg.start_ea, seg.end_ea - seg.start_ea) or b""
hits = []
for off in range(0, len(buf) - 6):
    if buf[off] == 0xFF and 0x90 <= buf[off+1] <= 0x97 and buf[off+2:off+6] == b"\xF0\x01\x00\x00":
        va = seg.start_ea + off
        f = ida_funcs.get_func(va)
        hits.append((va, f.start_ea if f else 0, (buf[off+1] & 7)))
print("  total call sites: %d" % len(hits))
regs = ["eax", "ecx", "edx", "ebx", "esp", "ebp", "esi", "edi"]
for va, fs, r in hits:
    print("  call %08X via [%s+1F0h]  in func %08X" % (va, regs[r], fs))

# ---- 全局 xref ----
hdr("xrefs to globals")
for g in (0x8F8528, 0x79D0C4, 0x79D0C8, 0x8F8270, 0x8F7A24):
    print("-- global %08X" % g)
    cnt = 0
    for xr in idautils.XrefsTo(g):
        f = ida_funcs.get_func(xr.frm)
        print("   ref %08X in func %s" % (xr.frm, ("%08X" % f.start_ea) if f else "(none)"))
        cnt += 1
        if cnt > 25:
            print("   ... (truncated)")
            break

print("")
print("ALL_DONE")
idc.qexit(0)
