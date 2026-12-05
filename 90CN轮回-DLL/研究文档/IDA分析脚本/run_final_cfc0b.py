# -*- coding: utf-8 -*-
"""第二轮: 判定类型枚举(sub_165E8E0 13-case) + 1DD9xxx 事件族 + 击杀计数写入点搜索"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs, ida_bytes

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_final_cfc0b.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def decompile(fn, addr):
    w(f"===== {fn} (0x{addr:X}) =====")
    try:
        f = ida_funcs.get_func(addr)
        if f is None:
            w("  (no function)")
            return
        cf = ida_hexrays.decompile(f)
        w(str(cf) if cf else "  (decompile failed)")
    except Exception as e:
        w(f"  (error {e})")

def binsearch_off(off, desc):
    """搜索 [reg+OFF] 的写指令: 手工字节扫描全部段 (rm 0..7, 不含 esp/SIB)"""
    offbytes = off.to_bytes(4, "little")
    hits = []
    pats = []
    for rm in range(0, 8):
        modrm = 0x80 | rm
        for opcode, kind in [(0xC7, "mov dword [r+off], imm"),
                             (0x89, "mov [r+off], reg"),
                             (0xFF, "inc/dec [r+off]"),
                             (0x01, "add [r+off], reg")]:
            pats.append((bytes([opcode, modrm]) + offbytes, kind))
    for seg in idautils.Segments():
        seg_bytes = ida_bytes.get_bytes(seg, idc.get_segm_end(seg) - seg)
        if not seg_bytes:
            continue
        for pat, kind in pats:
            start = 0
            while True:
                i = seg_bytes.find(pat, start)
                if i < 0:
                    break
                hits.append((seg + i, kind))
                start = i + 1
    hits.sort()
    w(f"--- {desc} (off=0x{off:X}) 共 {len(hits)} 处写点 ---")
    for ea, kind in hits[:80]:
        w(f"  0x{ea:08X} func={idc.get_func_name(ea)} : {kind}")
    return hits

# ============ A. 判定类型枚举 ============
w("########## A. 判定类型 (a1+696=0x2B8) 枚举 ##########")
w("")
w("--- sub_136CFC0 唯一调用者 sub_1382FD0 ---")
decompile("sub_1382FD0 (sub_136CFC0 caller)", 0x1382FD0)
w("")
w("--- sub_165E8E0 (+2B8h 13-case switch, 判定类型消费方) ---")
decompile("sub_165E8E0", 0x165E8E0)
w("")
w("--- dword_39A6EE8 (阈值表) xrefs ---")
for xr in idautils.XrefsTo(0x39A6EE8):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

# ============ B. 1DD9xxx 评分事件处理家族 ============
w("")
w("########## B. 1DD9xxx 评分事件处理家族 ##########")
w("")
for fn, addr in [("sub_1DD9180", 0x1DD9180), ("sub_1DD93B0", 0x1DD93B0),
                 ("sub_1DD9590", 0x1DD9590), ("sub_1DD97D0", 0x1DD97D0),
                 ("sub_1DD9960", 0x1DD9960), ("sub_1DD9AF0", 0x1DD9AF0),
                 ("sub_1DD9FB0", 0x1DD9FB0), ("sub_1DD44D0", 0x1DD44D0),
                 ("sub_1DD41B0", 0x1DD41B0), ("sub_1DD6300", 0x1DD6300),
                 ("sub_1DD24C0", 0x1DD24C0), ("sub_1DD2360", 0x1DD2360),
                 ("sub_1DD2350", 0x1DD2350), ("sub_1DD23F0", 0x1DD23F0),
                 ("sub_1DD59E0", 0x1DD59E0)]:
    decompile(fn, addr)
    w("")

# ============ C. 击杀计数写入点 (全二进制模式搜索) ============
w("########## C. 击杀/计数写入点搜索 ##########")
w("")
w("--- 结算管理器 +360/+364/+368 (0x168/0x16C/0x170) 写点 (inc/add/mov) ---")
for off in [0x168, 0x16C, 0x170]:
    binsearch_off(off, f"结算管理器 +0x{off:X} (360/364/368)")
w("")
w("--- score+3084 (0xC0C) 全二进制写点 ---")
binsearch_off(0xC0C, "score +0xC0C (3084)")
w("")
w("--- UI对象 +3831(0xEF7)/+3828(0xEF4)/+3830(0xEF6)/+3829(0xEF5) 写点 ---")
for off in [0xEF4, 0xEF5, 0xEF6, 0xEF7]:
    binsearch_off(off, f"UI对象 +0x{off:X}")

w("")
w("--- sub_1DD9E20 / sub_1DD5B20 / sub_1DD9180 的调用者全景 ---")
for addr, name in [(0x1DD9E20, "sub_1DD9E20"), (0x1DD5B20, "sub_1DD5B20"), (0x1DD9180, "sub_1DD9180")]:
    w(f"[{name}]")
    for xr in idautils.XrefsTo(addr):
        w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

log.close()
print("DONE")
