# -*- coding: utf-8 -*-
"""分析 0x037A7C44 虚表: 确认 manager 对象类型"""
import ida_auto, ida_bytes, idautils, ida_funcs, ida_hexrays, idc, ida_name

LOG = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_vt.txt"

def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")

ida_auto.auto_wait()
log("=== VTABLE 0x037A7C44 ===")

vt = 0x037A7C44
# 读虚表前 40 个函数指针
for i in range(40):
    fn = ida_bytes.get_dword(vt + i * 4)
    name = ida_funcs.get_func_name(fn)
    log("  [%02d] 0x%08X %s" % (i, fn, name))

# 虚表引用者
log("\nrefs to vtable:")
for x in idautils.XrefsTo(vt, 0):
    log("  0x%08X %s" % (x.frm, ida_funcs.get_func_name(x.frm)))

# 查看最近引用的函数是否有命名
log("\n=== done ===")
idc.save_database("", 0)
