# -*- coding: utf-8 -*-
"""40JP 伤害数字咽喉猎杀 第五轮：池化对象生成器全谱 + 拆位交叉。

第四轮定案（CRITHIT 全读）——特效生成习语：
  sprite = sub_42FCB0(0xE4)                 精灵池分配
  sub_431860(sprite, "xxx.ani", 1)          装载 ani
  obj = sub_44B6C0(0x11C)                   池化对象分配
  sub_44E0D0(obj, sprite, 1)                初始化
  mov [obj], offset ??_7CNRDPooledObject@@6B@   ← RTTI 存在！(CNRDPooledObject)
  sub_45FE80(this+0x74 管理器, 类型常量, 0, obj, 0, victim)   注册（CRITHIT 类型=2）
  [obj vtable+0x70](x, y, z)                设位置

→ 数字生成器 = 同习语但类型常量不同/带数值参数。本轮：
  A. CNRDPooledObject vtable 地址 + 所有写它的函数（=全部池化生成器）；
  B. sub_45FE80 全部调用者 + 各自推的类型常量；
  C. 解剖 0x4E0E30（虚、表现街区、含除10）与 0x4DB480（25 调用者、角色街区、含除10）；
  D. sub_44B6C0 / sub_42FCB0 调用者的池尺寸谱。
"""
import ida_auto, ida_funcs, idautils, ida_bytes, idc, ida_name

ida_auto.auto_wait()
LO, HI = 0x401000, 0x6C1000

def func_of(ea):
    f = ida_funcs.get_func(ea)
    return f.start_ea if f else None

def dump(ea, label, max_len=260):
    print("\n===== DISASM %s @ %08X =====" % (label, ea))
    fs = func_of(ea)
    if fs is None:
        print("  (not in a function)"); return
    f = ida_funcs.get_func(fs)
    print("  bounds %08X..%08X size=%d" % (f.start_ea, f.end_ea, f.end_ea - f.start_ea))
    n = 0
    for h in idautils.Heads(f.start_ea, f.end_ea):
        print("  %08X  %s" % (h, idc.generate_disasm_line(h, 0)))
        n += 1
        if n >= max_len:
            print("  ... (truncated)")
            break

# ---- A. CNRDPooledObject vtable 引用者 ----
print("##### A. CNRDPooledObject vtable 写入点")
vt = ida_name.get_name_ea(0xffffffff if False else idc.BADADDR, "??_7CNRDPooledObject@@6B@")
if vt == idc.BADADDR:
    # 直接搜名字包含 CNRDPooledObject 的地址
    for ea, name in idautils.Names():
        if "CNRDPooledObject" in name:
            print("  name %s @ %08X" % (name, ea))
    vt = None
if vt:
    print("  vtable @ %08X" % vt)
    for x in idautils.XrefsTo(vt):
        fs = func_of(x.frm)
        print("  write-site %08X in func %s" % (x.frm, "%08X" % fs if fs else "?"))

# ---- B. sub_45FE80 调用者 + 类型常量 ----
print("\n##### B. sub_45FE80(effect注册) 调用者类型谱")
for x in idautils.XrefsTo(0x0045FE80):
    if not (LO <= x.frm < HI):
        continue
    # 向上找 push imm（类型常量是第2个参数 → 在 call 前的第2个 push）
    h = x.frm
    pushes = []
    for k in range(12):
        h = idc.prev_head(h)
        if h == idc.BADADDR:
            break
        m = idc.print_insn_mnem(h)
        if m == "push":
            pushes.append((h, idc.generate_disasm_line(h, 0)))
        elif m in ("call", "ret"):
            break
    fs = func_of(x.frm)
    print("  site %08X func %s pushes: %s" % (x.frm, "%08X" % fs if fs else "?",
          " | ".join(p[1] for p in pushes[:4])))

# ---- C. 拆位候选解剖 ----
dump(0x004E0E30, "cand-4E0E30(虚/表现街区/除10)")
dump(0x004DB480, "cand-4DB480(25调用者/角色街区/除10)")

# ---- D. 池分配尺寸谱 ----
print("\n##### D. 池分配调用者尺寸谱")
for alloc, aname in ((0x0044B6C0, "sub_44B6C0(池化对象)"), (0x0042FCB0, "sub_42FCB0(精灵池)")):
    sizes = {}
    for x in idautils.XrefsTo(alloc):
        if not (LO <= x.frm < HI):
            continue
        h = idc.prev_head(x.frm)
        sz = None
        for k in range(4):
            if h == idc.BADADDR:
                break
            if idc.print_insn_mnem(h) == "push":
                sz = idc.get_operand_value(h, 0)
                break
            h = idc.prev_head(h)
        fs = func_of(x.frm)
        sizes.setdefault(sz, []).append(fs or x.frm)
    print("  %s:" % aname)
    for sz in sorted(sizes, key=lambda v: (v is None, v)):
        fl = sizes[sz]
        print("    size=%s  n=%d  funcs=%s" % (("%X" % sz) if sz else "?", len(fl),
              " ".join("%08X" % f for f in sorted(set(fl))[:10])))

print("\nDONE")
idc.qexit(0)
