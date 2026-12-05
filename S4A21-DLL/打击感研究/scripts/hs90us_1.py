# -*- coding: utf-8 -*-
"""90US终末之光 hit stop 研究 R1：动画执行层——hit-lag 如何冻结动画帧
库: DFO_hitstop.i64 (主库只读副本)
输出: E:\\DOF LX\\90US终末之光-DLL\\打击感研究\\out\\hs90us_1.log
目标:
  1) 时间单位 getter sub_1E475B0 全文 + 全部 xrefs（60 消费者清点）
  2) 动画区 0x89C000-0x8AD000 九大消费者全量反编译
  3) hit-lag 管理器读侧：sub_11D2AA0 getter / dword_41623EC 全引用 / sub_11CF460 通道写入器全文
  4) 动画混合通道 24/32 写入器 sub_2C06F70 + 事件邮箱 sub_16EFB90 全文
"""
import idaapi, idautils, ida_hexrays, ida_funcs, ida_name

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_1.log"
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

def xrefs(ea, label):
    w(f"\n### xrefs to {ea:#x} ({label})")
    n = 0
    for x in idautils.XrefsTo(ea):
        fn = ida_funcs.get_func(x.frm)
        fname = ida_name.get_name(x.frm) or "?"
        owner = ida_name.get_name(fn.start_ea) if fn else "?"
        w(f"  {x.frm:#x} in {owner} (isfunc {ida_funcs.get_func(x.frm) is not None})")
        n += 1
    w(f"  total: {n}")

w("#" * 80)
w("# 90US hit stop R1: animation execution layer (hit-lag freeze site)")
w("#" * 80)

# --- 1) 时间单位 getter 全文 + xrefs ---
w("\n## 1. sub_1E475B0 time-unit getter")
dec(0x1E475B0)
xrefs(0x1E475B0, "time-unit getter")

# --- 2) 动画区九大消费者 ---
targets = [
    (0x89C030, "anim consumer 89C030"),
    (0x89C3A0, "anim consumer 89C3A0"),
    (0x89C6C0, "anim consumer 89C6C0"),
    (0x89CB00, "anim consumer 89CB00"),
    (0x8A6670, "anim consumer 8A6670"),
    (0x8A7020, "anim consumer 8A7020"),
    (0x8A74B0, "anim consumer 8A74B0"),
    (0x8A8B00, "anim consumer 8A8B00"),
    (0x8AD6D0, "anim consumer 8AD6D0"),
]
for ea, label in targets:
    w(f"\n## 2. {label}")
    dec(ea)

# --- 3) hit-lag 管理器读侧 ---
w("\n## 3. hit-lag manager read side")
dec(0x11D2AA0)   # manager getter
xrefs(0x41623EC, "hit-lag manager singleton dword_41623EC")
dec(0x11CF460)   # channel writer
xrefs(0x11CF460, "channel writer sub_11CF460")

# --- 4) 动画混合通道 24/32 + 事件邮箱 ---
w("\n## 4. animation blend channel 24/32 + event mailbox")
dec(0x2C06F70)   # blend channel writer
xrefs(0x2C06F70, "blend channel writer")
dec(0x16EFB90)   # event mailbox
xrefs(0x16EFB90, "event mailbox")

log.close()
idaapi.qexit(0)
