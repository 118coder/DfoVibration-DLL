# -*- coding: utf-8 -*-
"""sub_1E2B930 的 ebx 来源 + 评分等级实际存储位置"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_rank_ebx.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== sub_1E2B930 ebx 来源 ===")
w("")

# 1. sub_1E2B930 反编译头部 (ebx 赋值)
w("===== sub_1E2B930 开头 60 行 =====")
try:
    cf = ida_hexrays.decompile(0x1E2B930)
    for l in str(cf).splitlines()[:60]:
        w(l)
except Exception as e:
    w(f"ERR {e}")
w("")

# 2. 0x1E2B9ED 所在函数的调用参数 (mov [ebx+524h], esi 前 ebx 来源)
w("===== 0x1E2B9ED 前 30 条指令 (ebx 来源) =====")
fn = idaapi.get_func(0x1E2B9ED)
if fn:
    for ea in idautils.FuncItems(fn.start_ea):
        if 0x1E2B9C0 <= ea <= 0x1E2B9F0:
            w(f"  0x{ea:08X}: {idc.GetDisasm(ea)}")

# 3. sub_1E2B930 的调用者 (谁传 ebx/a2)
w("")
w("===== sub_1E2B930 调用者 =====")
for xr in idautils.XrefsTo(0x1E2B930):
    fn = idc.get_func_name(xr.frm)
    w(f"  0x{xr.frm:08X} func={fn} : {idc.GetDisasm(xr.frm)}")

# 4. 完整反编译 sub_1E2B930 看 ebx/a2 用途
w("")
w("===== sub_1E2B930 完整 (含 ebx 赋值) =====")
try:
    cf = ida_hexrays.decompile(0x1E2B930)
    txt = str(cf)
    for l in txt.splitlines():
        if 'ebx' in l.lower() or 'a2' in l or 'v14' in l or '524' in l or 'dword_4187B54' in l:
            w(f"  {l}")
except Exception as e:
    w(f"ERR {e}")

log.close()
print("DONE")
