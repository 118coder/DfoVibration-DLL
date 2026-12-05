# -*- coding: utf-8 -*-
"""40JP 伤害数字咽喉猎杀（从已知伤害路径反查公共被调者）。

已知节点（首测探针定案的每次命中级函数）：
  DMGAPPLY 0x4D8DF0  伤害应用虚函数（内含 SetHP 调用点 0x4D8E18）
  ATTACKED 0x4D49E0  被击回调(state 273)
  CRITHIT  0x4E85E0  CriticalHit.ani 暴击命中特效
  UNIONHIT 0x4E8770  UnionHit.ani 合击命中特效
  HITEFF   0x4E88A0  通用命中特效生成器

ACT1 定案架构：扣血结算 sub_4748D0 顺路调飘字咽喉 sub_470ED0 生成数字；
ACT5 定案形状：咽喉尾 = sprite_fetch(ID) -> ctor(obj, 值, 标志位)，ctor 按
  标志位 0x01/0x02/0x04/0x08/0x10 选数字精灵。
→ 本脚本：列各节点 caller/callee → 求公共 callee → 对邻域函数算
  「标志位立即数判形密度」排名 → dump 关键函数完整反汇编。
"""
import ida_auto, ida_funcs, idautils, ida_bytes, idc, ida_ua

ida_auto.auto_wait()

NODES = {
    "DMGAPPLY": 0x004D8DF0,
    "ATTACKED": 0x004D49E0,
    "CRITHIT":  0x004E85E0,
    "UNIONHIT": 0x004E8770,
    "HITEFF":   0x004E88A0,
}
LO, HI = 0x401000, 0x6C1000   # .text 大致范围（与上代脚本一致）
FLAG_IMM = {0x01, 0x02, 0x04, 0x08, 0x10, 0x20}

def in_text(ea):
    return LO <= ea < HI

def func_of(ea):
    f = ida_funcs.get_func(ea)
    return f.start_ea if f else None

def callers(ea):
    fs = func_of(ea)
    if fs is None: return []
    return sorted({x.frm for x in idautils.XrefsTo(fs) if in_text(x.frm)})

def callees(ea):
    """函数内所有 call 直接目标（限 .text），返回 [(target, call_site), ...]"""
    fs = func_of(ea)
    if fs is None: return []
    f = ida_funcs.get_func(fs)
    out = []
    for h in idautils.Heads(f.start_ea, f.end_ea):
        if idc.print_insn_mnem(h) == "call":
            t = idc.get_operand_value(h, 0)
            if in_text(t):
                out.append((t, h))
    return out

def flag_score(ea):
    """函数内 test/and/cmp 对标志位立即数的命中数 + 用过的标志集合"""
    fs = func_of(ea)
    if fs is None: return 0, set()
    f = ida_funcs.get_func(fs)
    hits, used = 0, set()
    for h in idautils.Heads(f.start_ea, f.end_ea):
        m = idc.print_insn_mnem(h)
        if m not in ("test", "and", "cmp"):
            continue
        for opi in (0, 1):
            if idc.get_operand_type(h, opi) == 5:   # o_imm
                v = idc.get_operand_value(h, opi)
                if v in FLAG_IMM:
                    hits += 1
                    used.add(v)
                    break
    return hits, used

def dump_disasm(ea, label, max_len=260):
    print("\n===== DISASM %s @ %08X =====" % (label, ea))
    fs = func_of(ea)
    if fs is None:
        print("  (not in a function)")
        return
    f = ida_funcs.get_func(fs)
    n = 0
    for h in idautils.Heads(f.start_ea, f.end_ea):
        print("  %08X  %s" % (h, idc.generate_disasm_line(h, 0)))
        n += 1
        if n >= max_len:
            print("  ... (truncated, func size %d)" % (f.end_ea - f.start_ea))
            break

# ---------- A. 各节点 caller / callee ----------
print("### A. 已知节点邻域")
node_callees = {}
for name, ea in NODES.items():
    cl = callees(ea)
    node_callees[name] = set(t for t, _ in cl)
    print("\n[%s %08X] callers=%d callees=%d" % (name, ea, len(callers(ea)), len(cl)))
    print("  callers:", " ".join("%08X" % c for c in callers(ea)[:24]))
    for t, site in cl[:40]:
        print("    -> %08X (site %08X)" % (t, site))

# ---------- B. 公共被调者 ----------
print("\n### B. 公共被调者（伤害路径共享函数 = 飘字咽喉候选）")
names = list(NODES)
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        a, b = names[i], names[j]
        common = node_callees[a] & node_callees[b]
        if common:
            print("  %s ∩ %s: %s" % (a, b, " ".join("%08X" % c for c in sorted(common))))

# ---------- C. 邻域函数标志位判形密度排名 ----------
print("\n### C. 标志位判形密度（两度邻域）")
frontier = set()
for s in node_callees.values():
    frontier |= s
level2 = set()
for t in frontier:
    for t2, _ in callees(t):
        level2.add(t2)
pool = frontier | level2
scored = []
for t in pool:
    sc, used = flag_score(t)
    if sc >= 3 and len(used) >= 2:
        f = ida_funcs.get_func(t)
        sz = (f.end_ea - f.start_ea) if f else 0
        nc = len(callers(t))
        scored.append((sc, len(used), t, sz, nc, used))
scored.sort(reverse=True)
for sc, nu, t, sz, nc, used in scored[:40]:
    print("  score=%-2d flags=%d %08X size=%-5d callers=%-3d used=%s"
          % (sc, nu, t, sz, nc, " ".join("%02X" % u for u in sorted(used))))

# ---------- D. 关键函数完整反汇编 ----------
dump_disasm(NODES["DMGAPPLY"], "DMGAPPLY(伤害应用, 含SetHP)", 300)
dump_disasm(NODES["HITEFF"], "HITEFF(通用命中特效生成器)", 200)

# HITEFF 的调用者 = 每次命中的表现层调度者（数字生成大概率是它的兄弟调用）
print("\n### D2. HITEFF/CRITHIT/UNIONHIT 的调用者函数")
seen_callers = set()
for name in ("HITEFF", "CRITHIT", "UNIONHIT"):
    for c in callers(NODES[name]):
        fs = func_of(c)
        if fs and fs not in seen_callers:
            seen_callers.add(fs)
            print("  %s caller func: %08X (call site %08X)" % (name, fs, c))

print("\nDONE")
idc.qexit(0)
