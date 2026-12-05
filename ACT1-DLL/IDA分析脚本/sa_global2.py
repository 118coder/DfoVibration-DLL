# sa_global2.py — 老版本全局锚点深挖（第二轮）
#  1. 热全局 写/读 分离 + setter 函数定位（mov dword_X,reg 的所在函数）
#  2. 热全局周边 ±0x800 hexdump（找"全局对象缓存区"簇结构）
#  3. AOB 扫描: 89 B3 24 05 00 00 与 89 83 24 05 00 00 (mov [reg+0x524],reg 评分等级写入)
#  4. 行为事件字符串 OnDamage/OnAttack/OnTargetDie/OnMyDie/OnStartBattle/OnUseSkill + 引用
#  5. 关键全局 setter/reader 伪代码摘录
import re
import collections

import ida_ida
import ida_bytes
import ida_hexrays
import ida_segment
import idautils
import idc

OUT_PATH = r"E:\LX\DfoVibration_OLD\数据分析结果\sa_global2_result.txt"
f = open(OUT_PATH, "w", encoding="utf-8", errors="replace")

def w(*args):
    print(*args, file=f)

min_ea = ida_ida.inf_get_min_ea()
max_ea = ida_ida.inf_get_max_ea()
w("=== ENV ===")
w(f"min_ea={min_ea:#x} max_ea={max_ea:#x}")

HOT = {"BF163C": 0xBF163C, "B75A14": 0xB75A14, "B5B380": 0xB5B380,
       "B5DC68": 0xB5DC68, "BEF7D0": 0xBEF7D0}

def seg_of(ea):
    seg = ida_segment.getseg(ea)
    if seg:
        return f"{seg.start_ea:#x}-{seg.end_ea:#x} {ida_segment.get_segm_name(seg)} perm={seg.perm}"
    return "?"

def hexdump(ea, n, bytes_per_line=16):
    b = ida_bytes.get_bytes(ea, n)
    if b is None:
        return "<no bytes>"
    res = []
    for i in range(0, n, bytes_per_line):
        chunk = b[i:i + bytes_per_line]
        hexs = " ".join("%02X" % c for c in chunk)
        asc = "".join(chr(c) if 32 <= c < 127 else "." for c in chunk)
        res.append("0x%08X  %-*s  %s" % (ea + i, bytes_per_line * 3, hexs, asc))
    return "\n".join(res)

w("")
w("===== 1. HOT GLOBALS write/read split + setter functions =====")
for name, ea in HOT.items():
    seg = seg_of(ea)
    val = None
    try:
        val = ida_bytes.get_wide_dword(ea)
    except Exception:
        pass
    writes = []
    reads = 0
    try:
        xrefs = list(idautils.XrefsTo(ea))
    except Exception:
        xrefs = []
    for x in xrefs:
        try:
            line = idc.generate_disasm_line(x.frm, 0)
        except Exception:
            line = ""
        lo = line.lower()
        # 写判定：目标操作数就是该全局（mov dword_X,'/'mov dword_X, ... 或 lea 后 stos）
        hit = False
        for op in ("dword_", "flt_", "off_", "byte_", "word_", "qword_", "unk_"):
            if op + name.lower() in lo:
                hit = True
                break
        if hit:
            # 指令里该全局出现在第 2 个 token（来源/目标）。保守：mov/lea 且目标=全局
            m = re.search(r"\b(mov|lea|stos|and|or|xor|add|sub|inc|dec)\b\s+(\w+_%s)" % name.lower(), lo)
            if m and m.group(1) in ("mov", "lea", "stos"):
                fn = idc.get_func_name(x.frm) or "?"
                writes.append((x.frm, m.group(1), fn))
            else:
                reads += 1
        else:
            reads += 1
    vs = f"{val:#x}" if val is not None else "?"
    w(f"{name} ea={ea:#x} seg={seg} val={vs} "
      f"xrefs={len(xrefs)} writes~={len(writes)} reads~={reads}")
    for frm, mnem, fn in writes[:15]:
        w(f"   WRITE @{frm:#x} [{mnem}] in {fn}")
    if not writes:
        w("   (no direct mov-dest write found among first xrefs)")

w("")
w("===== 2. NEIGHBORHOOD HEXDUMP of hot globals (find cache cluster) =====")
for name, ea in HOT.items():
    if name == "BEF7D0":
        continue
    w(f"--- {name} @ {ea:#x} ±0x600 ---")
    w(hexdump(ea - 0x100, 0x200))
    w("")

w("")
w("===== 3. AOB SCAN mov [reg+0x524], reg (score-rank write analog) =====")
pattern1 = bytes([0x89, 0xB3, 0x24, 0x05, 0x00, 0x00])  # mov [ebx+524h], esi
pattern2 = bytes([0x89, 0x83, 0x24, 0x05, 0x00, 0x00])  # mov [eax+524h], ecx
code_ranges = [(0x401000, 0x998000), (0xD3C000, 0xDED000)]

def scan(pat, label):
    hits = []
    for s, e in code_ranges:
        buf = ida_bytes.get_bytes(s, e - s)
        if buf is None:
            continue
        pos = 0
        while True:
            i = buf.find(pat, pos)
            if i < 0:
                break
            ea = s + i
            fn = idc.get_func_name(ea) or "?"
            hits.append((ea, fn))
            pos = i + 1
    w(f"{label}: {len(hits)} hits")
    for ea, fn in hits[:30]:
        w(f"   hit @{ea:#x} in {fn}")

scan(pattern1, "89 B3 24 05 00 00 (mov [ebx+0x524], esi)")
scan(pattern2, "89 83 24 05 00 00 (mov [reg+0x524], reg)")

w("")
w("===== 4. BEHAVIOR EVENT STRINGS (OnDamage/OnAttack/OnTargetDie/...) =====")
bkeys = ["ondamage", "onattack", "ontargetdie", "onmydie", "onstartbattle",
         "onuseskill", "onactionend", "onent", "onchangestate", "onresetcombodamage"]
strmap = collections.defaultdict(list)
for s in idautils.Strings():
    try:
        ss = str(s)
    except Exception:
        continue
    sl = ss.lower()
    for k in bkeys:
        if k in sl:
            strmap[k].append((s.ea, ss[:140]))
for k in bkeys:
    lst = strmap.get(k, [])
    w(f"[{k}] -> {len(lst)}")
    for ea, ss in lst[:12]:
        try:
            xr = list(idautils.XrefsTo(ea))
        except Exception:
            xr = []
        srcs = ", ".join(f"{x.frm:#x}" for x in xr[:8])
        w(f"   str@{ea:#x} '{ss}' xrefs={len(xr)} [d:{sum(1 for x in xr if x.type==idc.dr_O)} "
          f"c:{sum(1 for x in xr if x.type==idc.fl_CN)}] src={srcs}")

w("")
w("===== 4b. dungeon/battle/GAMESCORE strings near result UI =====")
dkeys = ["dungeon", "battle", "gamesscore", "score"]
cnt = 0
for s in idautils.Strings():
    try:
        ss = str(s)
    except Exception:
        continue
    sl = ss.lower()
    if any(k in sl for k in dkeys) and len(ss) < 60:
        try:
            xr = list(idautils.XrefsTo(s.ea))
        except Exception:
            xr = []
        if xr:
            srcs = ", ".join(f"{x.frm:#x}:{idc.get_func_name(x.frm) or '?'}" for x in xr[:4])
            w(f"str@{s.ea:#x} '{ss}' xrefs={len(xr)} src={srcs}")
            cnt += 1
            if cnt >= 60:
                break
w(f"(total printed {cnt})")

w("")
w("===== 5. PSEUDOCODE of key setters/readers =====")
# B5B380 setter: sub_42DCB0 (known). B75A14: find a write func. 直接反编译小函数作证据
for ea, label in [(0x42DCB0, "sub_42DCB0 (B5B380 setter)"),
                  (0x4A2900, "sub_4A2900 (result UI, B5DC68/B75A14 reader)")]:
    try:
        cf = ida_hexrays.decompile(ea)
        txt = str(cf)
        w(f"----- {label} @ {ea:#x} -----")
        # 只保留含全局的行 + 前后 3 行
        lines = txt.splitlines()
        out_lines = []
        for i, ln in enumerate(lines):
            if re.search(r"(?:dword|flt|off|byte|word|qword|unk)_[0-9A-Fa-f]{5,8}", ln):
                for j in range(max(0, i - 3), min(len(lines), i + 4)):
                    out_lines.append((j, lines[j]))
        seen = set()
        for j, ln in out_lines:
            if j in seen:
                continue
            seen.add(j)
            w(f"{j:4d}: {ln}")
    except Exception as e:
        w(f"decompile {ea:#x} FAIL: {e}")

f.close()
print("DONE sa_global2")
idc.qexit(0)