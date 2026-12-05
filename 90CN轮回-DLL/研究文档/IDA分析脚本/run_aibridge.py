# -*- coding: utf-8 -*-
import idaapi, idautils, idc, ida_funcs, ida_hexrays, ida_name

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_aibridge.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

# 1. 找 register_AIBridge 地址
reg_ea = idc.get_name_ea_simple("register_AIBridge")
w(f"register_AIBridge = 0x{reg_ea:X}" if reg_ea != idc.BADADDR else "register_AIBridge NOT FOUND")

# 2. 关键字符串地址
w("")
w("=== 关键字符串地址 ===")
for name, addr in [
    ("getBuffCount", 0x0377BEC8),
    ("getAirComboHpRate", 0x0377BE80),
    ("OnResetComboDamage", 0x036BE024),
    ("aerialComboRemainDamage", 0x036BE234),
]:
    w(f"  {name} = 0x{addr:X}")

# 3. 反编译 register_AIBridge, 看注册表 (字符串 -> 函数指针)
w("")
if reg_ea != idc.BADADDR:
    f = ida_funcs.get_func(reg_ea)
    if f:
        cf = ida_hexrays.decompile(f)
        if cf:
            w("===== register_AIBridge 反编译 =====")
            w(str(cf))
        else:
            w("decompile failed")
    else:
        w("no function at register_AIBridge")

# 4. 直接 dump register_AIBridge 反汇编, 找 getBuffCount 附近
w("")
w("=== register_AIBridge 反汇编 (找 getBuffCount/getAirComboHpRate 注册表项) ===")
if reg_ea != idc.BADADDR:
    # 搜索 push 字符串地址的指令
    for ea in range(reg_ea, reg_ea + 0x4000):
        d = idc.GetDisasm(ea)
        if "getBuffCount" in d or "getAirComboHpRate" in d or "OnResetComboDamage" in d or "RemainDamage" in d:
            w(f"  0x{ea:08X}: {d}")

log.close()
print("DONE")
