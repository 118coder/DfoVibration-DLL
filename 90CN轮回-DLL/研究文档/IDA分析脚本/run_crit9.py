# -*- coding: utf-8 -*-
"""搜索 mov byte ptr [reg+0xEF7] 等 - 用二进制模式直接搜 3831=0xEF7"""
import idaapi, idautils, idc, ida_search, ida_bytes

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_crit9.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 伤害类型字段写入 (二进制搜索) ===")
w("")

# mov byte ptr [reg+0EF7h], imm8: 88 /r 形式: 88 83/87/86/8B/96/97/8E/8F 97 0E 00 00
# 即 modrm = 10000bbb (byte写) + disp32 = F7 0E 00 00
# 搜索常见模式: C6 83 F7 0E 00 00 xx (mov byte ptr [ebx+0EF7h], imm8)
patterns = {
    '0EF7 (3831)': ['C683F70E0000', 'C687F70E0000', 'C686F70E0000', 'C68BF70E0000',
                    'C696F70E0000', 'C697F70E0000', 'C68EF70E0000', 'C68FF70E0000',
                    '8883F70E0000', '8887F70E0000', '8886F70E0000'],
    '0EF6 (3830)': ['C683F60E0000', 'C687F60E0000', 'C686F60E0000', 'C68BF60E0000',
                    '8883F60E0000', '8887F60E0000', '8886F60E0000'],
    '0EF4 (3828)': ['C683F40E0000', 'C687F40E0000', 'C686F40E0000', 'C68BF40E0000',
                    '8883F40E0000', '8887F40E0000', '8886F40E0000'],
}
for tag, pats in patterns.items():
    w(f"===== {tag} =====")
    found = set()
    for hexpat in pats:
        p = bytes.fromhex(hexpat)
        ea = 0x401000
        while ea < 0x5294000:
            data = idc.get_bytes(ea, len(p))
            if data == p:
                fn = idc.get_func_name(ea)
                if fn not in found:
                    found.add(fn)
                    w(f"  func={fn} @ 0x{ea:X} : {idc.GetDisasm(ea)}")
                ea += len(p)
            else:
                ea += 1
            if ea % 0x200000 == 0:
                pass
    w(f"total funcs: {len(found)}")
    w("")

log.close()
print("DONE")
