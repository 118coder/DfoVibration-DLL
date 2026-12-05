# -*- coding: utf-8 -*-
"""搜评分文字 dstr key 使用处 (背击/破招文字产生点)"""
import idaapi, idautils, idc, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_dstr.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

KEYS = {
    0x39A72AC: "槽12文字",
    0x39A7290: "槽13文字",
    0x39A72C8: "槽10文字",
    0x39A732C: "槽9文字",
    0x39A7388: "槽15文字",
    0x39A73BC: "槽14文字(特殊受击)",
    0x39A7418: "槽6文字",
    0x39A7434: "槽7文字",
    0x39A7454: "槽2文字",
    0x39A7488: "槽1文字",
    0x39A73E0: "候选11",
    0x39A7400: "候选12",
}

for key, label in KEYS.items():
    w(f"##### {label} (dword 0x{key:X}) 使用处 #####")
    n = 0
    for x in idautils.XrefsTo(key, 0):
        fn = ida_funcs.get_func_name(x.frm)
        w(f"  @ 0x{x.frm:X} in {fn}: {idc.GetDisasm(x.frm)}")
        n += 1
        if n > 8:
            w("  ..."); break
    if n == 0:
        w("  (无引用)")
    w("")

log.close()
print("DONE")
