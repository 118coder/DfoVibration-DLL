# -*- coding: utf-8 -*-
"""列出全部镜头震动来源: sub_1E25540/sub_1E268F0 调用者 + 语义"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_cam3.txt"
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

w("########## A. sub_1E268F0 ([shake screen] 唯一转发入口) 调用者 ##########")
w("")
for xr in idautils.XrefsTo(0x1E268F0):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

w("")
w("########## B. sub_1E25540 (相机震动核心) 全部调用者 (完整) ##########")
w("")
cnt = 0
funcs = {}
for xr in idautils.XrefsTo(0x1E25540):
    fn = idc.get_func_name(xr.frm)
    funcs[fn] = funcs.get(fn, 0) + 1
    cnt += 1
w(f"总调用点 {cnt} 处, 去重后 {len(funcs)} 个函数:")
for fn, c in sorted(funcs.items(), key=lambda x: -x[1]):
    w(f"  {fn}: {c} 次调用")

w("")
w("########## C. sub_218D5B0 ([shake screen] 调用者2) 里的 sub_1E268F0 上下文 ##########")
w("")
decompile("sub_218D5B0", 0x218D5B0)

log.close()
print("DONE")
