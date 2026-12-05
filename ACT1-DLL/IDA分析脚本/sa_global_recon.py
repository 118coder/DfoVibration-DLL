# sa_global_recon.py — 老版本全局对象锚点侦察
# 由 sub_42DCB0(UI/结算UI加载构造) + sub_4A2900(BattleDungeon结算界面构造) 反编译出发：
#   1. 提取全部全局引用并按频率排序
#   2. 对 top 引用做 XrefsTo 统计（热指针 = 被引次数多 -> 全局对象基址候选）
#   3. 检测 "全局 = 分配结果"（new/malloc 落全局）写入模式 -> 结算对象/管理器指针候选
#   4. 数据段 0xE8D000-0xF33000 指针阵列扫描（对象池/表格候选）
#   5. 0x599000-0x59A000 区域字符串及其引用（关卡/地图状态线索）
# 结束 qexit(0)，不保存数据库。
import re
import collections

import ida_ida
import ida_bytes
import ida_funcs
import ida_hexrays
import idautils
import idc

OUT_PATH = r"E:\LX\DfoVibration_OLD\数据分析结果\sa_global_result.txt"
f = open(OUT_PATH, "w", encoding="utf-8", errors="replace")

def w(*args):
    print(*args, file=f)

min_ea = ida_ida.inf_get_min_ea()
max_ea = ida_ida.inf_get_max_ea()
w("=== ENV ===")
w(f"min_ea={min_ea:#x} max_ea={max_ea:#x}")
for s in idautils.Segments():
    import ida_segment
    seg = ida_segment.getseg(s)
    name = ida_segment.get_segm_name(seg)
    w(f"seg {s:#x}-{seg.end_ea:#x} perm={seg.perm} {name}")
w("")

GLOB_RE = re.compile(r"\b(?:dword|flt|dbl|off|byte|word|qword|unk)_([0-9A-Fa-f]{1,8})\b")
ASSIGN_RE = re.compile(r"^\s*(?:dword|flt|dbl|off|byte|word|qword|unk)_([0-9A-Fa-f]{1,8})\s*=")
OFFSET_RE = re.compile(r"(?:dword|flt|dbl|off|byte|word|qword|unk)_([0-9A-Fa-f]{1,8})\s*\+\s*(0x[0-9A-Fa-f]+|\d+)")

def extract_globals(text):
    cnt = collections.Counter()
    writes = collections.Counter()
    offsets = collections.Counter()
    for m in GLOB_RE.finditer(text):
        cnt[m.group(1).upper()] += 1
    for line in text.splitlines():
        m = ASSIGN_RE.match(line)
        if m:
            writes[m.group(1).upper()] += 1
    for m in OFFSET_RE.finditer(text):
        offsets[m.group(1).upper()] += 1
    return cnt, writes, offsets

FUNCS = {"sub_42DCB0": 0x42DCB0, "sub_4A2900": 0x4A2900}
decomp = {}
perfunc = {}
writes_all = collections.Counter()
offsets_all = collections.Counter()

for name, ea in FUNCS.items():
    w(f"===== DECOMPILE {name} @ {ea:#x} =====")
    try:
        cf = ida_hexrays.decompile(ea)
        text = str(cf)
        decomp[name] = text
        w(f"[{len(text)} chars]")
        w(text)
    except Exception as e:
        w(f"DECOMPILE FAIL {name}: {e}")
        continue
    cnt, wcnt, ocnt = extract_globals(text)
    perfunc[name] = cnt
    writes_all.update(wcnt)
    offsets_all.update(ocnt)
    w("")
    w(f"===== GLOBAL REF FREQ in {name} (all, sorted) =====")
    for g, n in cnt.most_common():
        w(f"{g} {n}")
    w("")

w("")
w("===== WRITE-GLOBALS (global = ...) BOTH FUNCS =====")
for g, n in writes_all.most_common():
    w(f"WRITE {g} {n}")

w("")
w("===== OFFSET-USAGE (global + off) BOTH FUNCS =====")
for g, n in offsets_all.most_common():
    w(f"OFFSET {g} {n}")

w("")
inter = None
if "sub_42DCB0" in perfunc and "sub_4A2900" in perfunc:
    inter = set(perfunc["sub_42DCB0"]) & set(perfunc["sub_4A2900"])
    w("===== GLOBALS USED BY BOTH FUNCS (共享全局=跨子系统锚点候选) =====")
    for g in sorted(inter, key=lambda x: -x):
        w(f"{g} (42DCB0:{perfunc['sub_42DCB0'][g]}, 4A2900:{perfunc['sub_4A2900'][g]})")

w("")
# ---- 合并频率 + XrefsTo 热指针统计 ----
allc = collections.Counter()
for c in perfunc.values():
    allc.update(c)

def gval(ea):
    try:
        return ida_bytes.get_wide_dword(ea)
    except Exception:
        return None

hot = []
for g, n in allc.most_common(120):
    ea = int(g, 16)
    try:
        xn = len(list(idautils.XrefsTo(ea)))
    except Exception:
        xn = -1
    hot.append((ea, g, n, xn, gval(ea)))

w("===== TOP GLOBALS COMBINED + XREFS (hot pointer) =====")
for ea, g, n, xn, val in hot:
    vs = f"{val:#x}" if val is not None else "?"
    w(f"{g} ea={ea:#x} freq={n} xrefs={xn} val={vs}")

w("")
w("===== HOT-SORT BY XREFS (top 60, with xref source samples) =====")
for ea, g, n, xn, val in sorted(hot, key=lambda t: -(t[3] if t[3] >= 0 else -1))[:60]:
    srcs = []
    try:
        for x in list(idautils.XrefsTo(ea))[:12]:
            fn = idc.get_func(x.frm)
            srcs.append(f"{x.frm:#x}" + (f"<{idc.get_func_name(x.frm)}>" if fn else ""))
    except Exception:
        srcs = ["?"]
    vs = f"{val:#x}" if val is not None else "?"
    w(f"{g} freq={n} xrefs={xn} val={vs} src=[{'; '.join(srcs)}]")

w("")
# 全局地址分布（确认全局在哪一段）
w("===== GLOBAL ADDR RANGES (from combined) =====")
addrs = [int(g, 16) for g in allc]
if addrs:
    w(f"count={len(addrs)} min={min(addrs):#x} max={max(addrs):#x}")
    import ida_segment
    buckets = collections.Counter()
    for a in addrs:
        seg = ida_segment.getseg(a)
        if seg:
            buckets[ida_segment.get_segm_name(seg)] += 1
    for k, v in buckets.most_common():
        w(f"seg {k}: {v}")

w("")
# ---- 数据段指针阵列扫描 ----
w("===== DATA SEG POINTER-RUN SCAN 0xE8D000-0xF33000 =====")
def is_img_ptr(v):
    return min_ea <= v <= max_ea

runs = []
cur = []
for ea in range(0xE8D000, 0xF33000, 4):
    v = gval(ea)
    if v and (is_img_ptr(v) or (0x01000000 <= v <= 0x7FFFFFFF)):
        cur.append((ea, v))
    else:
        if len(cur) >= 8:
            runs.append(cur)
        cur = []
if len(cur) >= 8:
    runs.append(cur)
w(f"runs(len>=8 pointer-like dwords)={len(runs)}")
for r in sorted(runs, key=len, reverse=True)[:40]:
    w(f"run len={len(r)} start={r[0][0]:#x} end={r[-1][0]:#x} first8: " +
      ", ".join(f"{v:#x}" for _, v in r[:8]))

w("")
# ---- 0x599000-0x59A000 区域字符串 ----
w("===== STRINGS @0x599000-0x59A000 + xrefs =====")
nstr = 0
for s in idautils.Strings():
    if 0x599000 <= s.ea < 0x59A000:
        nstr += 1
        try:
            xr = list(idautils.XrefsTo(s.ea))
        except Exception:
            xr = []
        src = ", ".join(f"{x.frm:#x}" for x in xr[:10])
        w(f"str@{s.ea:#x} '{str(s)[:100]}' xrefs={len(xr)} src=[{src}]")
w(f"total strings in range={nstr}")

f.close()
print("DONE sa_global_recon")
idc.qexit(0)