# -*- coding: utf-8 -*-
# sa_ui1 final: 确认 sub_8E7C70 的 this 基址与数组填充处; sub_8E8890 语义; dump 后半段反汇编
import idaapi, idautils, idc, ida_hexrays, ida_funcs, re

OUT = r"E:\LX\DfoVibration_OLD\数据分析结果\sa_ui1_final.txt"
buf = []
def log(s=""):
    buf.append(str(s))
def brief(ea, maxlines, label):
    log("=" * 70)
    f = ida_funcs.get_func(ea)
    if f:
        log("%s 0x%08X (0x%08X-0x%08X) 引用者:%d" % (label, ea, f.start_ea, f.end_ea, len(list(idautils.XrefsTo(ea)))))
    else:
        log("%s 0x%08X (非函数)" % (label, ea))
    try:
        lines = str(ida_hexrays.decompile(ea)).split("\n")
        log("  伪代码 %d 行, 显示 %d:" % (len(lines), maxlines))
        for i, l in enumerate(lines[:maxlines], 1):
            log("  %4d: %s" % (i, l))
    except Exception as e:
        log("  decompile 失败: %r" % e)
    log("")

# 1) sub_8E8890: 注册动作核心
brief(0x8E8890, 55, "[1] sub_8E8890 (注册核心)")
# 2) sub_8E5C40
brief(0x8E5C40, 30, "[2] sub_8E5C40 (从 this+2 取对象)")
# 3) 后半段反汇编 0x42E0D0 - 0x42E3C1, 看 sub_8E7C70 的调用模式 (this 来源)
log("#" * 70)
log("[3] sub_42DCB0 后半段反汇编 (0x42E0D0-0x42E3C1)")
ea = 0x42E0D0
end = 0x42E3C1
while ea < end:
    log("  0x%08X: %s" % (ea, idc.generate_disasm_line(ea, 0)))
    ea = idc.next_head(ea)
    if ea == idc.BADADDR:
        break
log("")
# 4) 找谁往 manager(this) 的 +8 数组填充元素: 搜 sub_8E8890 内对 this+8 / push 相关
log("#" * 70)
log("[4] sub_8E8890 内对 this+8 / this+9 的写引用检查(通过反汇编 operands)")
f8 = ida_funcs.get_func(0x8E8890)
if f8:
    for e in idautils.FuncItems(0x8E8890):
        d = idc.generate_disasm_line(e, 0)
        if re.search(r'\[e..\s*\+\s*8\]|\[e..\s*\+\s*9\]|\+ 8\]|\+ 9\]', d, re.I):
            log("  0x%08X: %s" % (e, d))
log("")
# 5) dword_B5B380 的使用者 (全局 manager 指针)
log("#" * 70)
log("[5] dword_B5B380 (全局 manager 指针) 的部分数据引用")
cnt = 0
for x in idautils.XrefsTo(0xB5B380):
    log("  0x%08X: %s" % (x.frm, idc.generate_disasm_line(x.frm, 0)))
    cnt += 1
    if cnt > 40:
        log("  ... (截断)")
        break
log("")
# 6) 数组元素类型线索: sub_8E7C70 的调用者之一 dump (例如 0x40BE30 里怎么用返回的指针)
log("#" * 70)
log("[6] 示例: 0x40BE30 (sub_42DCB0 调用者) 中 sub_8E7C70 的用法片段")
try:
    lines = str(ida_hexrays.decompile(0x40BE30)).split("\n")
    for i, l in enumerate(lines, 1):
        if "8E7C70" in l or "8E7DD0" in l or "8E7C00" in l or "B5B380" in l:
            lo = max(0, i - 3)
            hi = min(len(lines), i + 3)
            for j in range(lo, hi):
                log("  L%4d: %s" % (j + 1, lines[j]))
            log("  ...")
except Exception as e:
    log("  失败: %r" % e)

with open(OUT, "w", encoding="utf-8") as fo:
    fo.write("\n".join(buf))
print("DONE final: %d lines" % len(buf))
idc.qexit(0)