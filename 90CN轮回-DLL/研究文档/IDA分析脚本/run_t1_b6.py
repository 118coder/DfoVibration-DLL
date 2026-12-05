# -*- coding: utf-8 -*-
"""任务1-批次6: +6559写入者 + 事件149分发 + 0x6228引用 + sub_276D580反汇编"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs, ida_bytes

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_t1_b6.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def decompile(fn, addr):
    w(f"===== {fn} (0x{addr:X}) =====")
    try:
        f = ida_funcs.get_func(addr)
        if f is None:
            w("  (no function)")
            return
        cf = ida_hexrays.decompile(f)
        w(str(cf) if cf else "  (decompile failed)")
    except Exception as e:
        w(f"  (error {e})")

def binsearch_write(off, desc):
    offbytes = off.to_bytes(4, "little")
    hits = []
    for seg in idautils.Segments():
        seg_bytes = ida_bytes.get_bytes(seg, idc.get_segm_end(seg) - seg)
        if not seg_bytes:
            continue
        for rm in range(0, 8):
            modrm = 0x80 | rm
            for opcode, kind in [(0xC7, "mov dword [r+off], imm"), (0x89, "mov [r+off], reg"),
                                 (0xFF, "inc/dec [r+off]"), (0x01, "add [r+off], reg")]:
                pat = bytes([opcode, modrm]) + offbytes
                start = 0
                while True:
                    i = seg_bytes.find(pat, start)
                    if i < 0:
                        break
                    hits.append((seg + i, kind))
                    start = i + 1
    w(f"--- {desc} (0x{off:X}) 共 {len(hits)} 处 ---")
    for ea, kind in hits[:50]:
        w(f"  0x{ea:08X} func={idc.get_func_name(ea)} : {kind}")

def binsearch_read(off, desc):
    offbytes = off.to_bytes(4, "little")
    hits = []
    for seg in idautils.Segments():
        seg_bytes = ida_bytes.get_bytes(seg, idc.get_segm_end(seg) - seg)
        if not seg_bytes:
            continue
        for rm in range(0, 8):
            modrm = 0x80 | rm
            for opcode, kind in [(0x8B, "mov reg, [r+off]"), (0x3B, "cmp reg, [r+off]")]:
                pat = bytes([opcode, modrm]) + offbytes
                start = 0
                while True:
                    i = seg_bytes.find(pat, start)
                    if i < 0:
                        break
                    hits.append((seg + i, kind))
                    start = i + 1
    w(f"--- {desc} (0x{off:X}) 共 {len(hits)} 处读 ---")
    for ea, kind in hits[:50]:
        w(f"  0x{ea:08X} func={idc.get_func_name(ea)} : {kind}")

w("########## A. 玩家对象 +6559 (偏移 26236) ##########")
w("")
binsearch_write(26236, "+6559 写入")
w("")
binsearch_read(26236, "+6559 读取")

w("")
w("########## B. 玩家对象 +25128 (0x6228) 列表 ##########")
w("")
binsearch_read(25128, "+0x6228 读取")
w("")
binsearch_write(25128, "+0x6228 写入")

w("")
w("########## C. sub_276D580 (事件分发) 反汇编 ##########")
w("")
f = ida_funcs.get_func(0x276D580)
if f:
    w(f"函数范围 0x{f.start_ea:X} - 0x{f.end_ea:X}")
    # 输出前 200 条指令
    cnt = 0
    for ea in range(f.start_ea, min(f.end_ea, f.start_ea + 2000)):
        d = idc.GetDisasm(ea)
        if d:
            w(f"  0x{ea:08X}: {d}")
            cnt += 1
            if cnt >= 200:
                break
else:
    w("  (no function)")
w("")
w("--- sub_276D580 xrefs (前30) ---")
cnt = 0
for xr in idautils.XrefsTo(0x276D580):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
    cnt += 1
    if cnt >= 30:
        break

w("")
w("########## D. p_i 事件 149 (0x95) 接收者: 搜 push 95h 后 p_i+8 调用 ##########")
w("")
seen = set()
for xr in idautils.XrefsTo(0x4294EF4 if False else 0):
    pass
# p_i = 0x4189AB8, 搜索 "p_i" 引用函数中含 push 95h 的
for xr in idautils.XrefsTo(0x4189AB8):
    fn = idc.get_func_name(xr.frm)
    if fn in seen:
        continue
    seen.add(fn)
    f = ida_funcs.get_func(xr.frm)
    if f is None:
        continue
    for ea in range(f.start_ea, f.end_ea):
        if idc.print_insn_mnem(ea) == "push" and idc.get_operand_value(ea, 0) == 0x95:
            # 看其后 30 字节内是否有 call [..+8]
            for ea2 in range(ea, min(ea + 30, f.end_ea)):
                d = idc.GetDisasm(ea2)
                if "call" in d and "+8" in d:
                    w(f"  push 95h @0x{ea:08X} ({fn}) -> {d} @0x{ea2:08X}")
                    break

log.close()
print("DONE")
