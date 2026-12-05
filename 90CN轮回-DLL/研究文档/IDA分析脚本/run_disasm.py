# -*- coding: utf-8 -*-
import idaapi, idautils, idc, ida_bytes

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_disasm_verify.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def dump(ea, n, tag):
    w(f"--- {tag} @ 0x{ea:X} ---")
    for i in range(n):
        a = ea + i
        w(f"  0x{a:08X}: {idc.GetDisasm(a)}")

w("=== 1. GetExtensionPool 调用点 (sub_1E2CE10 内, 确定 this 来源) ===")
# call @ 0x1E2CE48
dump(0x1E2CE30, 12, "call GetExtensionPool")

w("")
w("=== 2. sub_1825E60 getter (确认 +3831 读取方式) ===")
dump(0x1825E60, 8, "sub_1825E60")

w("")
w("=== 3. sub_1593960 闪避判定 (确认 n2500+856 调用) ===")
dump(0x1593960, 40, "sub_1593960")

w("")
w("=== 4. sub_1DD4D60 (确认 n2500+3028 调用方式, 作为 vtable 调用范式) ===")
dump(0x1DD4D60, 20, "sub_1DD4D60")

w("")
w("=== 5. n2500 全局定义处 (0x4294CE8 是对象还是指针?) ===")
dump(0x4294CE8, 4, "n2500 global")

w("")
w("=== 6. ui_manager_frame_owner_global 定义处 (0x4189AC0) ===")
dump(0x4189AC0, 4, "ui_manager_frame_owner_global")

log.close()
print("DONE")
