# -*- coding: utf-8 -*-
"""快速字节搜索: 用 find_binary 等价 - idc 无, 用 ida_search 编译模式"""
import idaapi, idautils, idc, ida_idaapi

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_crit10.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 伤害类型字段写入 (bin_search 编译模式) ===")
w("")

import ida_bytes
# 搜索 C6 83/87/86/8B/96/97/8E/8F F7 0E 00 00 (mov byte ptr [reg+0EF7h], imm8)
# 和 88 xx F7 0E 00 00 (mov [reg+0EF7h], r8)
modrm_low = ['83', '87', '86', '8B', '96', '97', '8E', '8F', '85', '84', '82', '81', '80', '89', '88', '8A', '8C', '8D', '92', '93', '94', '95', '90', '91', '98', '99']
for off, offname in [('F7', '3831'), ('F6', '3830'), ('F4', '3828')]:
    w(f"===== +{offname} (0x{off}) 写入 =====")
    found = set()
    for rm in modrm_low:
        for prefix in ['C6', '88', '89']:
            pat = bytes.fromhex(prefix + rm + off + '0E0000')
            try:
                ea = ida_bytes.bin_search(0x401000, 0x5294000, pat, None, len(pat), 0)
                while ea != idc.BADADDR:
                    fn = idc.get_func_name(ea)
                    if fn not in found:
                        found.add(fn)
                        w(f"  {prefix}{rm} @ 0x{ea:X} func={fn} : {idc.GetDisasm(ea)}")
                    ea = ida_bytes.bin_search(ea + len(pat), 0x5294000, pat, None, len(pat), 0)
            except Exception:
                pass
    w(f"total funcs: {len(found)}")
    w("")

log.close()
print("DONE")
