# -*- coding: utf-8 -*-
"""8 槽场景表: sub_1DD39E0 调用者 + 292 槽写入方"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_rank_special4.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 8槽场景表分析 ===")
w("")

# sub_1DD39E0 调用者
w("===== sub_1DD39E0 调用者 =====")
for xr in idautils.XrefsTo(0x1DD39E0):
    fn = idc.get_func_name(xr.frm)
    w(f"  0x{xr.frm:08X} func={fn} : {idc.GetDisasm(xr.frm)}")

# sub_1DD4D60 调用者 (评分对象使用场景)
w("")
w("===== sub_1DD4D60 调用者 =====")
for xr in idautils.XrefsTo(0x1DD4D60):
    fn = idc.get_func_name(xr.frm)
    w(f"  0x{xr.frm:08X} func={fn} : {idc.GetDisasm(xr.frm)}")

# 292*idx+272 模式: 搜索该偏移的写者 (场景数据更新)
w("")
w("===== 292 槽写入: 搜索 [reg+292*..] 附近调用 sub_2C66980 的写场景函数 =====")
# sub_1593BE0 与 sub_1593960 是 355 状态 1/2 的分支, 反编译
for ea, tag in [(0x1593BE0, "1593BE0"), (0x1593960, "1593960")]:
    w(f"===== sub_{tag} =====")
    try:
        cf = ida_hexrays.decompile(ea)
        w(str(cf))
    except Exception as e:
        w(f"ERR {e}")
    w("")

log.close()
print("DONE")
