# -*- coding: utf-8 -*-
"""伤害类型常量分布 + sub_1593960 触发链 (暴击/破招/背击)"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_crit2.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 暴击/破招/背击 判定触发链 ===")
w("")

# 1. sub_1593960 调用者 (特殊判定触发者)
w("===== sub_1593960 调用者 =====")
for xr in idautils.XrefsTo(0x1593960):
    fn = idc.get_func_name(xr.frm)
    w(f"  0x{xr.frm:08X} func={fn} : {idc.GetDisasm(xr.frm)}")

# 2. sub_1593BE0 调用者 (场景A)
w("")
w("===== sub_1593BE0 调用者 =====")
for xr in idautils.XrefsTo(0x1593BE0):
    fn = idc.get_func_name(xr.frm)
    w(f"  0x{xr.frm:08X} func={fn} : {idc.GetDisasm(xr.frm)}")

# 3. sub_DFCC90 (a6 判定: 霸体/无敌) 调用者
w("")
w("===== sub_DFCC90 (a6 特殊判定) 调用者 =====")
for xr in idautils.XrefsTo(0xDFCC90):
    fn = idc.get_func_name(xr.frm)
    w(f"  0x{xr.frm:08X} func={fn}")

# 4. 搜索 sub_2F222E0 类型常量分布 (256/257 等攻击类型)
w("")
w("===== sub_2F222E0 调用 + 常量比较 =====")
for xr in idautils.XrefsTo(0x2F222E0):
    fn = idc.get_func_name(xr.frm)
    d = idc.GetDisasm(xr.frm)
    if '==' in d or '==' in d:
        w(f"  0x{xr.frm:08X} func={fn} : {d}")

# 5. sub_1593A50 / sub_15938D0 (总评等级)
w("")
w("===== sub_1593A50 / sub_15938D0 =====")
for ea in [0x1593A50, 0x15938D0]:
    try:
        cf = ida_hexrays.decompile(ea)
        w(f"----- sub_{ea:X} -----")
        w(str(cf))
    except Exception as e:
        w(f"ERR {e}")

log.close()
print("DONE")
