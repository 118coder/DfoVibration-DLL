# -*- coding: utf-8 -*-
"""评分细分事件源: UI类型字段全局 + 击杀点写入 + 特殊判定 return 8 分支"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_rank_events.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 评分细分事件源 ===")
w("")

# 1. ui_manager_frame_owner_global 地址
w("===== ui_manager_frame_owner_global 地址 =====")
for name in ['ui_manager_frame_owner_global']:
    ea = idc.get_name_ea_simple(name)
    w(f"{name} = 0x{ea:X}" if ea != idc.BADADDR else f"{name} NOT FOUND")

# 2. sub_1DD9B70 中 v5 写入后调用 sub_1DD4B90 的位置 (击杀点)
w("")
w("===== sub_1DD9B70 中 sub_1DD4B90 调用点 =====")
for xr in idautils.XrefsTo(0x1DD4B90):
    fn = idc.get_func_name(xr.frm)
    w(f"  0x{xr.frm:08X} func={fn} : {idc.GetDisasm(xr.frm)}")

# 3. sub_1593960 return 8 分支指令 (极限闪避)
w("")
w("===== sub_1593960 中 return 8 分支 (搜索 mov eax,8) =====")
fn = idaapi.get_func(0x1593960)
if fn:
    for seg in idautils.FuncItems(fn.start_ea):
        d = idc.GetDisasm(seg)
        if 'mov     eax, 8' in d or 'mov     eax,8' in d or 'mov     al, 8' in d:
            w(f"  0x{seg:08X}: {d}")

# 4. sub_1E2B9ED 上下文: 评分等级写入前的调用 (等级来源)
w("")
w("===== sub_1E2B930 中 sub_1DD2100 调用点 =====")
for xr in idautils.XrefsTo(0x1DD2100):
    fn = idc.get_func_name(xr.frm)
    if fn == 'sub_1E2B930':
        for ea in range(xr.frm - 20, xr.frm + 10, 4):
            if idaapi.is_loaded(ea):
                w(f"  0x{ea:08X}: {idc.GetDisasm(ea)}")

log.close()
print("DONE")
