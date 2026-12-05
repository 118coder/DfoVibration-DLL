# -*- coding: utf-8 -*-
"""第十三轮: 任务3/2/4 收尾 - 相机对象 + 死亡通知 + 技能镜头 + 玩家位置/速度"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_final_cfc0m.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def decompile(fn, addr):
    w(f"===== {fn} (0x{addr:X}) =====")
    try:
        f = ida_funcs.get_func(addr)
        if f is None:
            w("  (no function)")
            return
        cf = ida_hexrays.decompile(f)
        w(str(cf) if cf else "  (decompile failed)")
    except Exception as e:
        w(f"  (error {e})")

# ============ 任务3: 相机对象 ============
w("########## 任务3: 相机对象 flt_3654DD8 ##########")
w("")
w("--- flt_3654DD8 xrefs ---")
for xr in idautils.XrefsTo(0x3654DD8):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
w("--- flt_3654DD8 附近数据 ---")
for i in range(-8, 9):
    ea = 0x3654DD8 + 4 * i
    v = idaapi.get_dword(ea)
    w(f"  0x{ea:08X} = 0x{v:08X}")

w("")
w("--- sub_1E26800 (技能镜头震动候选) ---")
decompile("sub_1E26800", 0x1E26800)
w("")
w("--- sub_1E268F0 ---")
decompile("sub_1E268F0", 0x1E268F0)

# ============ 任务2: 死亡/伤害通知 ============
w("")
w("########## 任务2: 死亡通知 sub_1E9F170 ##########")
w("")
decompile("sub_1E9F170", 0x1E9F170)
w("")
w("--- sub_1E9F170 xrefs ---")
for xr in idautils.XrefsTo(0x1E9F170):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

# ============ 任务4: 玩家位置/速度 ============
w("")
w("########## 任务4: 玩家位置/速度 (n2500) ##########")
w("")
w("--- sub_1E3B7D0 取位置 (vtable+364) 上下文: 搜索 n964 写入 ---")
ea = idc.get_name_ea_simple("n964")
w(f"n964 = 0x{ea:X}")
w("")
w("--- 玩家位置 getter 候选: sub_1DA52A00 / sub_1DA52A10 (sub_1DA1590 用过) ---")
decompile("sub_1D52A00 (位置x?)", 0x1D52A00)
w("")
decompile("sub_1D52A10 (位置y?)", 0x1D52A10)
w("")
w("--- n2500 vtable 移动相关槽: 搜索 vtable 0x036519xx 附近的移动函数 ---")
# sub_1D2FF60 等在 0x036519xx 有槽位, 打印该区域 vtable 全貌 (前 24 项)
base = 0x036519E0
for i in range(-8, 24):
    ea = base + 4 * i
    v = idaapi.get_dword(ea)
    if v and v < 0x40000000:
        nm = idc.get_func_name(v)
        w(f"  0x{ea:08X} -> 0x{v:08X} {nm}")

log.close()
print("DONE")
