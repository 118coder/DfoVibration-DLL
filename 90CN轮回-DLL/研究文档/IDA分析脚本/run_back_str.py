# -*- coding: utf-8 -*-
"""检查 0x2A96B859 处数据 + 搜引用 (背击文字)"""
import idaapi, idautils, idc, ida_bytes, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_back_str.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

ADDRS = [0x2A96B859, 0x2A96BA05, 0x2A96BC4F, 0x2A96BE7B, 0x2A96C09B]

w("##### 字符串地址处数据 (静态库) #####")
for a in ADDRS:
    b = [ida_bytes.get_byte(a + i) for i in range(24)]
    hexs = " ".join(f"{x:02X}" for x in b)
    w(f"  0x{a:X}: {hexs}")
    # 判断附近是否 ASCII
    asc = "".join(chr(x) if 32 <= x < 127 else '.' for x in b)
    w(f"          {asc}")

w("")
w("##### 搜代码引用 0x2A96B859 (push imm32) #####")
target = 0x2A96B859
n = 0
for x in idautils.XrefsTo(target, 0):
    fn = ida_funcs.get_func_name(x.frm)
    w(f"  @ 0x{x.frm:X} in {fn}: {idc.GetDisasm(x.frm)}")
    n += 1
    if n > 20:
        w("  ..."); break
w(f"  total={n}")

w("")
w("##### dstr 区段信息 (0x2A96B859 所在段) #####")
seg = idaapi.getseg(0x2A96B859)
if seg:
    w(f"  seg: {idaapi.get_segm_name(seg)} 0x{seg.start_ea:X}-0x{seg.end_ea:X}")
else:
    w("  (无段)")

log.close()
print("DONE")
