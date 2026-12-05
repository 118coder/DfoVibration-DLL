# -*- coding: utf-8 -*-
"""第十二轮: 任务2/3/4 线索 - 镜头震动 sub_1E25540 + 击杀计数家族 + 死亡回包 + 移动字段"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs, ida_bytes

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_final_cfc0l.txt"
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

# ============ 任务3: 镜头震动 ============
w("########## 任务3: 镜头震动 sub_1E25540 ##########")
w("")
decompile("sub_1E25540 (镜头震动)", 0x1E25540)
w("")
w("--- sub_1E25540 调用者 (前 50) ---")
cnt = 0
for xr in idautils.XrefsTo(0x1E25540):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
    cnt += 1
    if cnt >= 50:
        break

# ============ 任务1: 击杀计数家族 1CB6xxx ============
w("")
w("########## 任务1: 1CB6xxx 击杀计数家族 ##########")
w("")
for fn, addr in [("sub_1CB61E0", 0x1CB61E0), ("sub_1CB61F0", 0x1CB61F0),
                 ("sub_1CB2770", 0x1CB2770), ("sub_1CB5260", 0x1CB5260),
                 ("sub_1CB6250", 0x1CB6250), ("sub_1CB6260", 0x1CB6260),
                 ("sub_1CB6270", 0x1CB6270), ("sub_1CBBC60", 0x1CBBC60)]:
    decompile(fn, addr)
    w("")

# ============ 任务1: sub_1C58AC0 内 sub_1E2EB00 上下文 ============
w("")
w("########## 任务1: sub_1C58AC0 (槽10评分点触发) ##########")
w("")
decompile("sub_1C58AC0", 0x1C58AC0)

# ============ 任务1: sub_1D3B090 (计数评价触发) ============
w("")
w("########## 任务1: sub_1D3B090 (sub_1E31C70 调用者) ##########")
w("")
decompile("sub_1D3B090", 0x1D3B090)

# ============ 任务2: 死亡回包 ============
w("")
w("########## 任务2: 怪物死亡回包 ##########")
w("")
w("--- 搜索含 0026 的 reader/函数名 ---")
for nm in ["0026"]:
    for ea, name in idautils.Names():
        if "0026" in name:
            w(f"  0x{ea:08X} {name}")

w("--- 搜索 'death' / 'die' / 'kill' / 'dead' 相关函数名 ---")
for ea, name in idautils.Names():
    lname = name.lower()
    if any(k in lname for k in ["death", "dead", "killed", "onkill", "die_"]):
        w(f"  0x{ea:08X} {name}")

log.close()
print("DONE")
