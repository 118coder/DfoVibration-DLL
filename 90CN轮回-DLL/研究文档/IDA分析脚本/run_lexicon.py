# -*- coding: utf-8 -*-
"""词条震屏通用路径: sub_1CF64D0/sub_218D5B0 调用者 + 词条标志写入者"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_lexicon.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def xrefs_to(addr, label, limit=30):
    w(f"===== {label} (0x{addr:X}) xref =====")
    n = 0
    for x in idautils.XrefsTo(addr, 0):
        fn = ida_funcs.get_func_name(x.frm)
        w(f"  @ 0x{x.frm:X} in {fn}: {idc.GetDisasm(x.frm)}")
        n += 1
        if n > limit:
            w("  ..."); break
    w(f"  total={n}")

def decompile(fn, addr):
    w(f"===== {fn} (0x{addr:X}) =====")
    try:
        f = ida_funcs.get_func(addr)
        if f is None:
            w("  (no function)"); return
        cf = ida_hexrays.decompile(f)
        w(str(cf) if cf else "  failed")
    except Exception as e:
        w(f"  err {e}")

w("##### 1. sub_1CF64D0 (技能发动, [shake screen]) 调用者 #####")
xrefs_to(0x1CF64D0, "sub_1CF64D0")

w("")
w("##### 2. sub_218D5B0 case2 (技能事件) 调用者 #####")
xrefs_to(0x218D5B0, "sub_218D5B0")

w("")
w("##### 3. sub_1CF64D0 反编译 (看 +3352 词条标志条件) #####")
decompile("sub_1CF64D0", 0x1CF64D0)

log.close()
print("DONE")
