# -*- coding: utf-8 -*-
"""找同时读技能描述符 +0x128 / +0x12C（[shake screen] 解析出的震屏参数）的函数。"""
import ida_auto, ida_funcs, ida_bytes, idc, idautils

ida_auto.auto_wait()
lo, hi = 0x401000, 0x6C1000
TXT = ida_bytes.get_bytes(lo, hi - lo) or b""

def scan_read(disp_bytes):
    """mov reg, [reg+disp32] = 8B <modrm mod=10> ; 也收 8B 45/85 ? 不, 只取寄存器基址"""
    out = []
    st = 0
    while True:
        k = TXT.find(disp_bytes, st)
        if k < 0:
            break
        st = k + 1
        if k >= 2 and TXT[k-2] == 0x8B and (TXT[k-1] & 0xC0) == 0x80:   # mov r32, [r/m+disp32]
            out.append(lo + k - 2)
    return out

groups = {}
for name, disp in (("128", b'\x28\x01\x00\x00'), ("12C", b'\x2c\x01\x00\x00')):
    for va in scan_read(disp):
        f = ida_funcs.get_func(va)
        if f:
            groups.setdefault(f.start_ea, {}).setdefault(name, []).append(va)

print("### 读 +0x128 或 +0x12C 的函数")
rows = sorted(groups.items(), key=lambda kv: -(len(kv[1].get('128', [])) + len(kv[1].get('12C', []))))
for fs, s in rows[:30]:
    n = len(list(idautils.XrefsTo(fs)))
    print("   %08X  reads=%s  xrefs=%d  entry=%s" % (
        fs, {k: len(v) for k, v in s.items()}, n,
        (ida_bytes.get_bytes(fs, 12) or b'').hex(' ')))

print()
print("### 同时读 128 与 12C 的函数（震屏应用点强候选）")
for fs, s in sorted(groups.items()):
    if '128' in s and '12C' in s:
        n = len(list(idautils.XrefsTo(fs)))
        print("   %08X xrefs=%d entry=%s" % (fs, n, (ida_bytes.get_bytes(fs, 16) or b'').hex(' ')))

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\shake_field_readers.txt", "w", encoding="utf-8").write(
    "\n".join("%08X %s" % (fs, {k: [("%08X" % x) for x in v] for k, v in s.items()})
              for fs, s in sorted(groups.items())))
idc.qexit(0)
