# -*- coding: utf-8 -*-
"""hook 点指令边界检查"""
import idaapi, idautils, idc

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_rank_hookpts.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== hook 点指令边界 ===")
w("")

# 1. sub_1593960 return 8: 0x15939C7 mov eax,8 (5字节: B8 08 00 00 00)
w("===== 0x15939C7 (极限闪避 return 8) =====")
for ea in range(0x15939B0, 0x15939E0, 1):
    if idaapi.is_loaded(ea):
        w(f"  0x{ea:08X}: {idc.GetDisasm(ea)}")

# 2. sub_1DD9B70 击杀点写入前 0x1DD9CEC
w("")
w("===== 0x1DD9CEC (击杀点写入) 上下文 =====")
for ea in range(0x1DD9CC0, 0x1DD9D00, 1):
    if idaapi.is_loaded(ea):
        w(f"  0x{ea:08X}: {idc.GetDisasm(ea)}")

# 3. sub_1DD9B70 的 v5 计算终点 (sub_1DD4B90 前, v5=击杀点)
w("")
w("===== sub_1DD9B70 完整反编译 (击杀点公式) =====")
try:
    import ida_hexrays
    cf = ida_hexrays.decompile(0x1DD9B70)
    txt = str(cf)
    # 打印 v5 计算相关
    for l in txt.splitlines():
        if 'v5' in l or 'sub_1DD4B90' in l or 'LABEL_21' in l or 'LABEL_27' in l or 'return v5' in l:
            w(f"  {l}")
except Exception as e:
    w(f"ERR {e}")

log.close()
print("DONE")
