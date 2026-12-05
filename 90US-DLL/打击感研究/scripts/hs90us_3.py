# -*- coding: utf-8 -*-
"""90US终末之光 hit stop 研究 R3：帧冻结执行者 + 霸体 + 连击 + protobuf 下游
库: DFO_hitstop.i64 (主库只读副本)
输出: E:\\DOF LX\\90US终末之光-DLL\\打击感研究\\out\\hs90us_3.log
目标:
  1) sub_11D2AA0（管理器 getter）全部调用者 = 每帧读通道的时间缩放消费者候选
  2) 0x891xxx / 0x81c-0x843 / 0x841-8x3 时间单位消费者家族反编译（帧推进嫌疑现场）
  3) protobuf 事件包下游：dword_419A514 引用 + sub_1D2D170/sub_1D2D1D0
  4) 霸体：偏移 0x7FB4(32660) 原始字节扫描 + sub_1D33370（受击态查询）
  5) 连击：偏移 0x64E4(25860) 原始字节扫描 → 写点/读点函数清单
  6) stat 查询 sub_1ABFA90 全文（stat13 硬直抗性 / 攻速 stat）
"""
import idaapi, idautils, ida_hexrays, ida_funcs, ida_name, ida_bytes, ida_segment

OUT = r"E:\DOF LX\90US终末之光-DLL\打击感研究\out\hs90us_3.log"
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

def scan_imm32(imm, label, seg_start=None, seg_end=None):
    """在 .text 原始字节里小端扫描立即数，列出所在函数"""
    w(f"\n### imm32 scan {imm:#x} ({label})")
    seg = ida_segment.get_segm_by_name(".text")
    if seg is None:
        # 节名被混淆，取整个 0x401000-0x35E0000 近似区间
        start, end = seg_start or 0x401000, seg_end or 0x3600000
    else:
        start, end = seg.start_ea, seg.end_ea
    pat = imm.to_bytes(4, "little")
    addr = start
    found = {}
    while addr < end:
        addr = ida_bytes.bin_search(addr, end, pat, None, ida_bytes.BIN_SEARCH_FORWARD, ida_bytes.BIN_SEARCH_NOCASE)
        if addr == idaapi.BADADDR:
            break
        f = ida_funcs.get_func(addr)
        if f:
            found.setdefault(f.start_ea, []).append(addr)
        addr += 1
    w(f"  unique functions: {len(found)}")
    for fea, lst in sorted(found.items()):
        w(f"  func {fea:#x} ({ida_name.get_name(fea)}): {len(lst)} hits at {[hex(a) for a in lst[:8]]}")
    return found

w("#" * 80)
w("# 90US hit stop R3: frame-freeze executors + super armor + combo counter")
w("#" * 80)

# 1) 管理器 getter 全部调用者（只列清单，逐个反编译太大；抽小的）
w("\n## 1. manager getter callers")
getter_callers = {}
for x in idautils.XrefsTo(0x11D2AA0):
    f = ida_funcs.get_func(x.frm)
    if f:
        getter_callers[f.start_ea] = x.frm
w(f"  unique caller functions: {len(getter_callers)}")
for fea, xr in sorted(getter_callers.items()):
    w(f"  {fea:#x} ({ida_name.get_name(fea)}) xref@{xr:#x} lines={ida_funcs.get_func(fea).size()}")

# 反编译其中小型函数（<2000 指令字节），并全文输出中型
for fea in sorted(getter_callers):
    f = ida_funcs.get_func(fea)
    if f and f.size() <= 6000:
        w(f"\n### decompile getter-caller {fea:#x}")
        dec(fea)

# 2) 0x891xxx / 0x81c / 0x841 家族
w("\n## 2. time-unit consumer families")
for ea in [0x8915E0, 0x8918B0, 0x891D90, 0x892C10, 0x892FD0,
           0x81C440, 0x81C520, 0x81D660, 0x821530,
           0x841E80, 0x842F00, 0x843480]:
    w(f"\n### family member {ea:#x}")
    dec(ea)

# 3) protobuf 事件包下游
w("\n## 3. protobuf event packet downstream")
xrefs(0x419A514, "protobuf builder dword_419A514")
dec(0x1D2D170)
dec(0x1D2D1D0)

# 4) 霸体偏移 32660 (0x7FB4) + 受击态查询 sub_1D33370
w("\n## 4. super armor offset 32660 + hit-state query")
scan_imm32(32660, "super armor absorb counter this+32660")
dec(0x1D33370)

# 5) 连击计数 this+25860 (0x64E4)
w("\n## 5. combo counter offset 25860")
scan_imm32(25860, "combo counter this+25860")

# 6) stat 查询全文
w("\n## 6. stat query sub_1ABFA90")
dec(0x1ABFA90)
xrefs(0x1ABFA90, "stat query")

log.close()
idaapi.qexit(0)
