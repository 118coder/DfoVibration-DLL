# -*- coding: utf-8 -*-
"""第七阶段: 0x4189A88 直接寻址 [base+0x110] 访问 + 赋值点"""
import idaapi, idautils, idc, ida_hexrays, struct

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_score_130g.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

BASE = 0x04189A88

w("=== 第七阶段: 直接寻址分析 ===")
w("")

# 1. 所有引用 dword_4189A88 的指令, 找出 [dword_4189A88 + imm] 形式 (直接解引用)
w("-- 直接寻址 [dword_4189A88+imm] 的指令 --")
direct = {}
for xr in idautils.XrefsTo(BASE):
    d = idc.GetDisasm(xr.frm)
    if "dword_4189A88" in d:
        # 检查是否有 [dword_4189A88 + xxx] 偏移访问
        if "[" in d:
            direct.setdefault(xr.frm, d)
for ea, d in direct.items():
    fn = idc.get_func_name(ea)
    w(f"  0x{ea:08X}: {d}  func={fn}")
w(f"total direct-access insns: {len(direct)}")
w("")

# 2. 按 +0x110 过滤
w("-- [dword_4189A88+0x110] 专属 --")
for ea, d in direct.items():
    if "110h" in d or "+0x110" in d:
        fn = idc.get_func_name(ea)
        w(f"  0x{ea:08X}: {d}  func={fn}")
w("")

# 3. 赋值点: mov dword_4189A88, reg/imm (写)
w("-- 写 dword_4189A88 --")
for xr in idautils.XrefsTo(BASE):
    d = idc.GetDisasm(xr.frm)
    if "dword_4189A88" in d and "mov" in d.lower():
        prev = idc.prev_head(xr.frm)
        fn = idc.get_func_name(xr.frm)
        w(f"  0x{xr.frm:08X}: {d}   func={fn}")
w("")

# 4. 找到含 110h 直接寻址的函数, 反编译前几个
w("-- 含 [dword_4189A88+110h] 的函数反编译 --")
shown = 0
for ea, d in direct.items():
    if "110h" not in d:
        continue
    fn = idaapi.get_func(ea)
    if not fn:
        continue
    try:
        cf = ida_hexrays.decompile(fn.start_ea)
        w(f"===== {idc.get_func_name(fn.start_ea)} @ 0x{fn.start_ea:X} =====")
        lines = str(cf).splitlines()
        for i, l in enumerate(lines):
            if "4189A88" in l or "110" in l or "110h" in l:
                for j in range(max(0, i-3), min(len(lines), i+5)):
                    w(f"    {lines[j]}")
                w("    ---")
        shown += 1
        if shown >= 6:
            break
    except Exception as e:
        w(f"ERR {e}")
w("")

# 5. 评分字符串 'score' 'rating' 'rank' 相关全局 (已知评分相关)
w("-- 含 'score'/'rank' 命名的全局 --")
for ea in range(0x401000, 0x5294000, 4):
    nm = idc.get_name(ea)
    if nm and ('score' in nm.lower() or 'rank' in nm.lower() or 'rating' in nm.lower()):
        w(f"  0x{ea:08X}: {nm}")

log.close()
print("DONE ->", OUT)
