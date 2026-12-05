# -*- coding: utf-8 -*-
"""90US终末之光 hit stop 研究 R5：事件邮箱订阅链——帧冻结执行的最后一块拼图
库: DFO_hitstop.i64 (主库只读副本)
输出: E:\\DOF LX\\90US终末之光-DLL\\打击感研究\\out\\hs90us_5.log
目标:
  1) 发布原语 sub_2C07010 全文（订阅者链表结构 → 找到链表头全局）
  2) 初始化 sub_2C07730 + atexit 清理 sub_35FBA30 全文
  3) 寄存器全局族 dword_416D300-416D380 全部 xrefs（订阅注册函数就在其中）
  4) 编排器门函数族：sub_16E8A00 / sub_8AC300 / sub_8ABCA0 / sub_8ABC80 / sub_8ABBC0（演出资格判定）
  5) 通道获取原语 sub_11D0100 全文（215 行优先级仲裁——90CN 描述的原文证据）
  6) 发散：PVP/PVE 门 sub_1BD8A40 + 全员模式 sub_1AB4900
"""
import idaapi, idautils, ida_hexrays, ida_funcs, ida_name

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_5.log"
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
        owner = ida_name.get_name(fn.start_ea) if fn else "?"
        w(f"  {x.frm:#x} in {owner}")
        n += 1
    w(f"  total: {n}")

w("#" * 80)
w("# 90US hit stop R5: event-mailbox subscriber chain (frame-freeze executor)")
w("#" * 80)

# 1) 发布原语 + 初始化 + 清理
w("\n## 1. publish primitive + init + cleanup")
dec(0x2C07010)
dec(0x2C07730)
dec(0x35FBA30)
xrefs(0x2C07010, "publish primitive")

# 2) 寄存器全局族 xrefs（订阅注册点）
w("\n## 2. register globals xrefs (subscriber registration hunt)")
for ea in range(0x416D300, 0x416D384, 4):
    xrefs(ea, f"global {ea:#x}")

# 3) 编排器门函数族
w("\n## 3. orchestrator gate functions")
for ea in [0x16E8A00, 0x8AC300, 0x8ABCA0, 0x8ABC80, 0x8ABBC0]:
    w(f"\n### gate {ea:#x}")
    dec(ea)

# 4) 通道获取原语全文
w("\n## 4. channel acquire primitive full text")
dec(0x11D0100)

# 5) 发散：PVP/PVE 门
w("\n## 5. PVP/PVE gates (divergent exploration)")
dec(0x1BD8A40)
dec(0x1AB4900)

log.close()
idaapi.qexit(0)
