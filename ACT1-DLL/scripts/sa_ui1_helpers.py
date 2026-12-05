# -*- coding: utf-8 -*-
# sa_ui1 helpers: 补查 sub_8E7DD0/sub_8E7C70 等被调函数 + 调用者 sub_40BE30 + 干净字符串清单
import idaapi, idautils, idc, ida_hexrays, ida_funcs, re

OUT = r"E:\LX\DfoVibration_OLD\数据分析结果\sa_ui1_helpers_result.txt"
TARGET = 0x8E7DD0
buf = []
def log(s=""):
    buf.append(str(s))

def brief(ea, maxlines=60, label=""):
    log("=" * 70)
    name = idc.get_func_name(ea) or "(无名)"
    f = ida_funcs.get_func(ea)
    if f:
        log("%s 0x%08X %s (0x%08X-0x%08X)" % (label, ea, name, f.start_ea, f.end_ea))
        log("  引用者数: %d" % len(list(idautils.XrefsTo(ea))))
    else:
        log("%s 0x%08X %s (非函数!)" % (label, ea, name))
    try:
        t = str(ida_hexrays.decompile(ea))
        lines = t.split("\n")
        log("  伪代码 %d 行, 显示前 %d 行:" % (len(lines), maxlines))
        for i, l in enumerate(lines[:maxlines], 1):
            log("  %4d: %s" % (i, l))
        if len(lines) > maxlines:
            log("  ... (共 %d 行, 截断)" % len(lines))
    except Exception as e:
        log("  decompile 失败: %r" % e)
    log("")

# 1) 被调注册函数
brief(0x8E7DD0, 40, "[A] sub_8E7DD0 (字符串注册/加载, thiscall)")
brief(0x8E7C70, 40, "[B] sub_8E7C70 (UI 类型注册)")
brief(0x8E3E20, 30, "[C] sub_8E3E20")
brief(0x8E46D0, 30, "[D] sub_8E46D0")
brief(0x8E7C00, 30, "[E] sub_8E7C00")
brief(0x8E8450, 20, "[F] sub_8E8450 (构造函数)")

# 2) 调用者 sub_40BE30: 找调用 sub_42DCB0 的上下文
log("#" * 70)
log("[G] 调用者 sub_40BE30 与调用 sub_42DCB0 的上下文")
f = ida_funcs.get_func(0x40BE30)
if f:
    log("  函数 0x40BE30 (0x%08X-0x%08X) %s" % (f.start_ea, f.end_ea, idc.get_func_name(0x40BE30)))
    # 调用点上下文反汇编
    ea = 0x40C4D3
    up = []
    e = ea
    for _ in range(12):
        p = idc.prev_head(e)
        if p == idc.BADADDR: break
        up.append(p); e = p
    up.reverse()
    e = ea
    fwd = []
    for _ in range(6):
        fwd.append(e)
        e = idc.next_head(e)
        if e == idc.BADADDR: break
    for x in up + fwd:
        log("  0x%08X: %s" % (x, idc.generate_disasm_line(x, 0)))
    try:
        t = str(ida_hexrays.decompile(0x40BE30))
        lines = t.split("\n")
        log("  伪代码 %d 行, 显示前 120 行:" % len(lines))
        for i, l in enumerate(lines[:120], 1):
            log("  %4d: %s" % (i, l))
    except Exception as e:
        log("  decompile 失败: %r" % e)
else:
    log("  0x40BE30 非函数")

# 3) 干净字符串清单: 只抓 push 指令且目标是可读字符串
log("#" * 70)
log("[H] sub_42DCB0 内 push 的字符串完整清单 (按地址序)")
srcf = ida_funcs.get_func(0x42DCB0)
lst = []
for ea in sorted(idautils.FuncItems(0x42DCB0)):
    for n in range(2):
        v = idc.get_operand_value(ea, n)
        if not v:
            continue
        if srcf and srcf.start_ea <= v < srcf.end_ea:
            continue
        try:
            c = idc.get_strlit_contents(v, 400, idc.STRTYPE_C)
        except Exception:
            c = None
        if c and isinstance(c, bytes):
            try:
                s = c.decode('utf-8', 'replace')
            except Exception:
                s = repr(c)
            if len(s) > 8:
                nm = idc.get_name(v) or idc.generate_disasm_line(ea, 0)
                lst.append((ea, v, nm, s))
                break
for i, (ea, v, nm, s) in enumerate(lst, 1):
    log("  #%02d 0x%08X push 0x%08X  %-34s | %s" % (i, ea, v, nm, s[:60]))

with open(OUT, "w", encoding="utf-8") as fo:
    fo.write("\n".join(buf))
print("DONE helpers: %d lines" % len(buf))
idc.qexit(0)