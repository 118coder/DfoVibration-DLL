# -*- coding: utf-8 -*-
"""镜头震动完整指纹：找同时写 {+0x11C,+0x120} 与 {+0x164,+0x168} 的函数
（ACT1/ACT4 定案：a2/a3 存 this+0x11C/+0x120；a2==0 清 this+0x164/+0x168 停震）。"""
import ida_auto, ida_funcs, ida_bytes, idc, idautils

ida_auto.auto_wait()
lo, hi = 0x401000, 0x6C1000
TXT = ida_bytes.get_bytes(lo, hi - lo) or b""

def scan(disp_bytes):
    """找 mov [reg+disp32], reg 的 '89' 前缀（mod=10）→ 返回 VA 列表"""
    out = []
    st = 0
    pat = disp_bytes
    while True:
        k = TXT.find(pat, st)
        if k < 0:
            break
        st = k + 1
        if k >= 2 and TXT[k-2] == 0x89 and (TXT[k-1] & 0xC0) == 0x80:
            out.append(lo + k - 2)
    return out

groups = {}
for name, disp in (("11C", b'\x1c\x01\x00\x00'), ("120", b'\x20\x01\x00\x00'),
                   ("164", b'\x64\x01\x00\x00'), ("168", b'\x68\x01\x00\x00')):
    for va in scan(disp):
        f = ida_funcs.get_func(va)
        if f:
            groups.setdefault(f.start_ea, set()).add(name)

print("### 同时写 (11C|120) 与 (164|168) 的函数 = 镜头震动强指纹")
hit = 0
for fs, s in sorted(groups.items()):
    if ({"11C", "120"} & s) and ({"164", "168"} & s):
        n = len(list(idautils.XrefsTo(fs)))
        print("   %08X  writes=%s  codeXrefs=%d  entry=%s" % (
            fs, sorted(s), n, (ida_bytes.get_bytes(fs, 12) or b'').hex(' ')))
        hit += 1
print("   命中数:", hit)

print()
print("### 单写 (164|168) 的函数（停震侧）")
for fs, s in sorted(groups.items()):
    if ({"164", "168"} & s) and not ({"11C", "120"} & s):
        n = len(list(idautils.XrefsTo(fs)))
        if n >= 20:
            print("   %08X writes=%s xrefs=%d entry=%s" % (fs, sorted(s), n,
                  (ida_bytes.get_bytes(fs, 12) or b'').hex(' ')))

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\cam_fingerprint.txt", "w", encoding="utf-8").write(
    "\n".join("%08X %s" % (fs, sorted(s)) for fs, s in sorted(groups.items())))
idc.qexit(0)
