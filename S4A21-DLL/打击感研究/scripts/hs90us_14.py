# -*- coding: utf-8 -*-
"""90US终末之光 hit stop 研究 R14：受击硬直行为体解码（类 13 vtable off_39D4A5C）
库: DFO_hitstop.i64 (主库只读副本)
输出: E:\\DOF LX\\90US终末之光-DLL\\打击感研究\\out\\hs90us_14.log
目标:
  1) dump vtable off_39D4A5C 全槽（32 槽）→ 逐槽反编译（受击硬直行为体：施加/保持/解除如何作用于受方动画）
  2) 工厂类分发表定点: 0x10B05CC 邻域反汇编（类 13 的跳转上下文 + 兄弟类号映射）
  3) 若 vtable 槽内出现管理器通道写入（sub_11D0100/11CF460 写端族），追受方动画消费端
"""
import idaapi, idautils, ida_hexrays, ida_funcs, ida_name, ida_bytes, ida_ua

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_14.log"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")

def dec(ea, maxlines=400000):
    try:
        f = ida_funcs.get_func(ea)
        if not f:
            w(f"  [{ea:#x}] no func")
            return
        cf = ida_hexrays.decompile(f)
        if cf is None:
            w(f"  [{ea:#x}] decompile failed")
            return
        s = str(cf)
        lines = s.splitlines()
        w(f"===== {ea:#x} ({ida_name.get_name(ea)}) decompile ({len(lines)} lines) =====")
        for l in lines[:maxlines]:
            w(l)
        w(f"===== end {ea:#x} =====")
    except Exception as e:
        w(f"  [{ea:#x}] EXC {e}")

def is_func(ea):
    f = ida_funcs.get_func(ea)
    return f is not None and f.start_ea == ea

w("#" * 80)
w("# 90US hit stop R14: hit-stagger behavior body (class-13 vtable off_39D4A5C)")
w("#" * 80)

# 1) vtable 全槽
VT = 0x39D4A5C
w("\n## 1. class-13 vtable off_39D4A5C slots")
slots = []
for i in range(32):
    ea = VT + 4 * i
    v = ida_bytes.get_dword(ea)
    nm = ida_name.get_name(v) if is_func(v) else ""
    w(f"  +{4*i:#06x} @ {ea:#x}: {v:#010x} {('func ' + nm) if nm else ''}")
    if nm:
        slots.append((i, v, nm))

w(f"\n## 2. decompile all {len(slots)} real slots")
for i, v, nm in slots:
    w(f"\n  --- slot +{4*i:#06x}: {nm} ---")
    dec(v, maxlines=300)

# 3) 工厂分发表邻域（0x10B05CC 前后 0x100 字节反汇编）
w("\n## 3. factory dispatch neighborhood near 0x10B05CC")
ea = 0x10B05CC - 0x80
end = 0x10B05CC + 0x80
while ea < end:
    line = ida_ua.generate_disasm_line(ea, 0) or ""
    if line:
        w(f"  {ea:#x}: {line}")
    ea = ida_bytes.next_head(ea, end) if ida_bytes.next_head(ea, end) > ea else ea + 1

log.close()
idaapi.qexit(0)
