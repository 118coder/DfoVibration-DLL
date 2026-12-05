# -*- coding: utf-8 -*-
"""验证原版 i64 + 继续定位最终击杀候选"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_verify_i64.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 验证 i64 可打开 + 关键函数完整 ===")
w("")
# 验证之前定位的关键地址仍有效
for addr, name in [(0x1E25540, "sub_1E25540 相机震动"), (0x418A458, "n964 玩家位置"),
                   (0x4294CE8, "n2500"), (0x4187B54, "dword_4187B54 评分对象")]:
    b = ida_bytes.get_bytes(addr, 4)
    w(f"  {name} @0x{addr:08X}: bytes={b.hex() if b else 'N/A'}")

w("")
w("=== 确认 sub_1E25540 首指令 (变长hook校验) ===")
for ea in range(0x1E25540, 0x1E25550):
    d = idc.GetDisasm(ea)
    if d:
        w(f"  0x{ea:08X}: {d}")
    else:
        break

log.close()
print("DONE")
