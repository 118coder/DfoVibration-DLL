# -*- coding: utf-8 -*-
import idaapi, idautils, idc

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_getextpool.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== GetExtensionPool 调用点精确反汇编 (0x1E2CE48 前后) ===")
for ea in range(0x1E2CE40, 0x1E2CE50):
    w(f"  0x{ea:08X}: {idc.GetDisasm(ea)}")

w("")
w("=== sub_1593960 闪避 n2500+856 调用点 ===")
for ea in range(0x1593960, 0x15939D0):
    d = idc.GetDisasm(ea)
    if '856' in d or '358h' in d or 'call' in d or 'n2500' in d or 'mov     ecx' in d:
        w(f"  0x{ea:08X}: {d}")

w("")
w("=== sub_1DD5050 连击 n2500+1580 调用点 ===")
for ea in range(0x1DD5050, 0x1DD7000):
    d = idc.GetDisasm(ea)
    if '1580' in d or '62Ch' in d:
        w(f"  0x{ea:08X}: {d}")

w("")
w("=== 0xBD4 与 0x62C 十进制确认 (3028/1580) ===")
w(f"  0xBD4 = {0xBD4}, 0x62C = {0x62C}, 0x358 = {0x358} (856)")

log.close()
print("DONE")
