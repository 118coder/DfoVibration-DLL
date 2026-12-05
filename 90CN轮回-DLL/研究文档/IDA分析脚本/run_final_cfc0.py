# -*- coding: utf-8 -*-
"""任务1: 最终击杀(last kill)定位; 任务2: sub_136CFC0 24 case 语义(暴击/破招/背击分离)
数据源: DFO.exe.i64; 输出: ida_final_cfc0.txt"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_final_cfc0.txt"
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

# ============ 任务2: sub_136CFC0 24 case 语义 ============
w("########## 任务2: sub_136CFC0 判定分派 (a1+696) case 语义 ##########")
w("")

w("--- xrefs to sub_136CFC0 (判定分派) ---")
for xr in idautils.XrefsTo(0x136CFC0):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

w("")
w("--- xrefs to sub_1370DD0 / sub_1383970 / sub_138D9A0 (同类分派候选) ---")
for addr in [0x1370DD0, 0x1383970, 0x138D9A0]:
    w(f"[sub_{addr:X}]")
    for xr in idautils.XrefsTo(addr):
        w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

w("")
w("--- 引用 dword_4187B54 的函数中, 含 [x+2B8h](判定类型696) 写/读 的位置 ---")
seen = set()
for xr in idautils.XrefsTo(0x4187B54):
    fn = idc.get_func_name(xr.frm)
    if fn in seen:
        continue
    seen.add(fn)
    f = ida_funcs.get_func(xr.frm)
    if f is None:
        continue
    for ea in range(f.start_ea, f.end_ea):
        d = idc.GetDisasm(ea)
        if "2B8h" in d or "+696" in d:
            w(f"  0x{ea:08X} {fn} : {d}")

w("")
w("--- sub_136CFC0 调用的评分 getter 语义 (case 用) ---")
for fn, addr in [("sub_1DD3830(槽容器读, 第2参=索引)", 0x1DD3830),
                 ("sub_1DD38A0(槽容器读)", 0x1DD38A0),
                 ("sub_1DD22D0(容器取, 第1参=类型)", 0x1DD22D0),
                 ("sub_136B860(case17)", 0x136B860),
                 ("sub_136BDC0(case24)", 0x136BDC0),
                 ("sub_136C490", 0x136C490),
                 ("sub_136B340", 0x136B340),
                 ("sub_1DD4610(case7)", 0x1DD4610),
                 ("sub_1DD42F0(case10)", 0x1DD42F0),
                 ("sub_1DD3D20(case3)", 0x1DD3D20),
                 ("sub_1DD3DC0(case3)", 0x1DD3DC0),
                 ("sub_1DD3E60(case2)", 0x1DD3E60),
                 ("sub_1DD3F00(case2)", 0x1DD3F00)]:
    decompile(fn, addr)

w("")
w("--- sub_1DD22D0 的调用者 (谁在用击杀容器) ---")
for xr in idautils.XrefsTo(0x1DD22D0):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

w("")
w("--- sub_1DD3830 的调用者 ---")
for xr in idautils.XrefsTo(0x1DD3830):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

w("")
w("--- sub_1DD4B90(事件写入) 的调用者(全部, 看事件号18/16) ---")
for xr in idautils.XrefsTo(0x1DD4B90):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

# ============ 任务1: 最终击杀 ============
w("")
w("########## 任务1: 最终击杀 (last kill) 定位 ##########")
w("")

w("--- callers of sub_1DD9E20 (+3084 冲刷者) ---")
for xr in idautils.XrefsTo(0x1DD9E20):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

w("")
decompile("sub_1E24B50 (sub_1DD9E20 调用者1)", 0x1E24B50)
w("")
decompile("sub_1E3B7D0 (sub_1DD9E20 调用者2)", 0x1E3B7D0)
w("")
decompile("sub_1DD5B20 (调用者前置函数)", 0x1DD5B20)

w("")
w("--- 写 score+3084 (0xC0C) 的位置 (dword_4187B54 引用函数内) ---")
seen2 = set()
for xr in idautils.XrefsTo(0x4187B54):
    fn = idc.get_func_name(xr.frm)
    if fn in seen2:
        continue
    seen2.add(fn)
    f = ida_funcs.get_func(xr.frm)
    if f is None:
        continue
    for ea in range(f.start_ea, f.end_ea):
        d = idc.GetDisasm(ea)
        if "0C0Ch" in d or "+3084" in d:
            w(f"  0x{ea:08X} {fn} : {d}")

w("")
w("--- 引用 dword_4187B54 的结算/奖励函数 (最终击杀候选) ---")
for fn, addr in [("stage3_read_play_result_0022", 0),
                 ("stage3_read_clear_dungeon_reward_0023", 0),
                 ("stage3_render_settlement_clear_times", 0)]:
    ea = idc.get_name_ea_simple(fn)
    if ea == idc.BADADDR:
        # 尝试 idc.get_name_ea_simple 别名
        w(f"  {fn} NOT FOUND")
        continue
    w(f"  {fn} = 0x{ea:X}")
    decompile(fn, ea)

w("")
w("--- sub_1DD72C0 (sub_1DD8D40 尾调用, 事件16) xrefs ---")
for xr in idautils.XrefsTo(0x1DD72C0):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
decompile("sub_1DD72C0 (事件16发送)", 0x1DD72C0)

w("")
w("--- 键盘: OnTargetDie hook 地址 0x007884C0 附近函数名 ---")
ea = idc.get_name_ea_simple("sub_7884C0")
w(f"  sub_7884C0 = 0x{ea:X}")
w("  (hook 已装: HOOK_ON_TARGET_DIE=0x007884C0, VEV_TARGET_DIE=2 已有)")

log.close()
print("DONE")
