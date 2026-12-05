# -*- coding: utf-8 -*-
"""90US终末之光 hit stop 研究 R10：闭环最后一环——谁发布 785/786？
库: DFO_hitstop.i64 (主库只读副本)
输出: E:\\DOF LX\\90US终末之光-DLL\\打击感研究\\out\\hs90us_10.log
目标:
  1) 反编译五张子类虚表头部对的真身: sub_89D680 / sub_8A02E0 / sub_8A6640 / sub_8A9A60 / sub_8AD6A0
  2) dump qword_365B070（时间缩放→时长换算常数, double）及邻域
  3) 反编译 sub_2F222E0（事件对象 → 键读取器）
  4) 发布现场: 遍历 sub_2C07010 的调用者, 反编译文本中搜 785/786 常数 → 战斗层→动画层发布点
  5) 收尾链: sub_8A5D30 / sub_8A2E00 / sub_8A3F40
"""
import idaapi, idautils, ida_hexrays, ida_funcs, ida_name, ida_bytes, ida_segment

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_10.log"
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
w("# 90US hit stop R10: who publishes 785/786 + subclass true bodies")
w("#" * 80)

# 1) 五真身
w("\n## 1. subclass head-pair true bodies")
for ea, tag in ((0x89D680, "subclass A"), (0x8A02E0, "subclass B"),
                (0x8A6640, "subclass C"), (0x8A9A60, "subclass D"),
                (0x8AD6A0, "subclass E")):
    w(f"  --- {tag} ---")
    dec(ea)

# 2) 换算常数
w("\n## 2. conversion constant qword_365B070 + neighborhood")
for ea in (0x365B060, 0x365B068, 0x365B070, 0x365B078):
    lo = ida_bytes.get_dword(ea)
    hi = ida_bytes.get_dword(ea + 4)
    try:
        import struct
        d = struct.unpack("<d", struct.pack("<II", lo, hi))[0]
        w(f"  @ {ea:#x}: {hi:#010x}{lo:#010x}  as double = {d!r}  as float-pair = ({struct.unpack('<f', struct.pack('<I', lo))[0]!r}, {struct.unpack('<f', struct.pack('<I', hi))[0]!r})")
    except Exception as e:
        w(f"  @ {ea:#x}: {hi:#010x}{lo:#010x} (unpack fail {e})")

# 3) 事件键读取器
w("\n## 3. event-object key reader sub_2F222E0")
dec(0x2F222E0)

# 4) 发布现场: sub_2C07010 调用者中含 785/786
w("\n## 4. publishers of 785/786 (callers of sub_2C07010)")
PUB = 0x2C07010
try:
    callers = set()
    for xr in idautils.XrefsTo(PUB):
        f = ida_funcs.get_func(xr.frm)
        if f:
            callers.add(f.start_ea)
    w(f"  callers of sub_2C07010: {len(callers)}")
    hits = []
    for fea in sorted(callers):
        try:
            cf = ida_hexrays.decompile(fea)
            if cf is None:
                continue
            s = str(cf)
            for key in (785, 786):
                if f" {key}" in s or f"({key}" in s or f", {key})" in s or f"== {key}" in s:
                    hits.append((fea, key, len(s.splitlines())))
                    w(f"  PUB-CANDIDATE: {fea:#x} ({ida_name.get_name(fea)}) mentions {key}")
                    break
        except Exception:
            pass
    w(f"  total publisher candidates: {len(hits)}")
    # 反编译前 6 个候选
    for fea, key, _ in hits[:6]:
        w(f"\n  === publisher candidate {fea:#x} (key {key}) ===")
        dec(fea, maxlines=500)
except Exception as e:
    w(f"  EXC {e}")

# 兜底: 直接全代码段扫立即数 785/786 与 sub_2C07010 调用同函数共现太慢——
# 改扫哪些函数把 785/786 作为发布键传给任意函数（粗筛: 函数内同时出现 push 785 与 call [发布原语特征]）
w("\n## 4b. fallback: functions containing imm 785 near a call (text scan of decompiled callers above only)")

# 5) 收尾链
w("\n## 5. subclass C finish chain")
dec(0x8A5D30)
dec(0x8A2E00)
dec(0x8A3F40)

log.close()
idaapi.qexit(0)
