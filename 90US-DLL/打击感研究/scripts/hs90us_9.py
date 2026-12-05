# -*- coding: utf-8 -*-
"""90US终末之光 hit stop 研究 R9：订阅者子类覆写函数定性（哪个子类是 hit-lag 执行者）
库: DFO_hitstop.i64 (主库只读副本)
输出: E:\\DOF LX\\90US终末之光-DLL\\打击感研究\\out\\hs90us_9.log
目标:
  1) 反编译五张子类虚表的全部动画区覆写函数（16 个）——看它们如何把时间缩放施加到动画帧推进
  2) 反编译基类行为对 sub_54CD70/sub_54E240/sub_54E250（默认行为对照）
  3) 五个子类虚表地址附近扫 XrefsTo → 构造点 → 谁在实例化每类订阅者
  4) sub_2FC8D20（订阅者队列原语）+ sub_2C649C0（审计操作码 191）
"""
import idaapi, idautils, ida_hexrays, ida_funcs, ida_name, ida_bytes

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_9.log"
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

w("#" * 80)
w("# 90US hit stop R9: subscriber subclass override bodies + constructor sites")
w("#" * 80)

# 1) 五张子类虚表的覆写函数
w("\n## 1. subclass anim override bodies")
w("### vt 0x36F543C pair")
dec(0x89D3A0)
dec(0x89D3B0)
w("### vt 0x36F5AD4 pair")
dec(0x89F780)
dec(0x89F770)
w("### vt 0x36F6D68 (8 overrides)")
for ea in (0x8A57B0, 0x8A57A0, 0x8A6110, 0x8A2AC0, 0x8A19C0, 0x8A4CD0, 0x8A4FB0, 0x8A2A80):
    dec(ea)
w("### vt 0x36F74C8 pair")
dec(0x8A9740)
dec(0x8A9730)
w("### vt 0x36F80B4 pair")
dec(0x8ACBF0)
dec(0x8ACBE0)

# 2) 基类默认行为对照
w("\n## 2. base default behavior pair")
dec(0x54CD70)
dec(0x54E240)
dec(0x54E250)

# 3) 子类虚表构造点（扫虚表指针附近的代码引用）
w("\n## 3. constructor sites: xrefs near subclass vtable pointers")
for vt_first, label in (
    (0x36F543C, "subclass A (89D3 pair)"),
    (0x36F5AD4, "subclass B (89F7 pair)"),
    (0x36F6D68, "subclass C (8A57 8-overrides)"),
    (0x36F74C8, "subclass D (8A97 pair)"),
    (0x36F80B4, "subclass E (8ACB pair)"),
):
    w(f"  --- {label}: scanning refs to [{vt_first-0x40:#x}, {vt_first+0x24:#x}] ---")
    found = False
    ea = vt_first - 0x40
    while ea <= vt_first + 0x20:
        try:
            for xr in idautils.XrefsTo(ea):
                cf = ida_funcs.get_func(xr.frm)
                owner = f"{cf.start_ea:#x} ({ida_name.get_name(cf.start_ea)})" if cf else "no-func"
                w(f"    ref to {ea:#x} from {xr.frm:#x} in {owner}")
                found = True
        except Exception:
            pass
        ea += 4
    if not found:
        w("    (no direct xrefs)")

# 4) 队列原语 + 审计
w("\n## 4. subscriber queue primitive + audit opcode 191")
dec(0x2FC8D20)
dec(0x2C649C0)

log.close()
idaapi.qexit(0)
