# -*- coding: utf-8 -*-
"""评分对象创建 + 1DD系列方法 (判定写入)"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_rank_1dd.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 评分对象 1DD 系列方法 ===")
w("")

# 1. 创建点 0x1ADC7D0 上下文
w("===== 0x1ADC7D0 附近 (创建评分对象) =====")
fn = idaapi.get_func(0x1ADC7D0)
if fn:
    w(f"func: {idc.get_func_name(fn.start_ea)} @ 0x{fn.start_ea:X}")
    for seg in idautils.FuncItems(fn.start_ea):
        if seg >= 0x1ADC780 and seg <= 0x1ADC810:
            w(f"  0x{seg:08X}: {idc.GetDisasm(seg)}")

# 2. 1DD 系列方法反编译
w("")
for ea, tag in [(0x1DD3690, "1DD3690"), (0x1DD3760, "1DD3760"), (0x1DD46B0, "1DD46B0"),
                (0x1DD8D40, "1DD8D40"), (0x1DD9B70, "1DD9B70"), (0x1DD9E20, "1DD9E20"),
                (0x1DD4040, "1DD4040 综合")]:
    w(f"===== sub_{tag} =====")
    try:
        cf = ida_hexrays.decompile(ea)
        w(str(cf))
    except Exception as e:
        w(f"ERR {e}")
    w("")

log.close()
print("DONE")
