# sa_global4.py — 第四轮：主管理器访问器 + 怪物列表存储定位
#  1. sub_9054C0 （主管理器访问器，+36/+40 被写）→ 返回哪个全局
#  2. sub_75F280 (aMonster/aMonsterLst 怪物列表加载) → 存入哪个全局
#  3. sub_4356D0 的调用者（boot 链确认）
import re
import collections

import ida_hexrays
import idautils
import idc

OUT_PATH = r"E:\LX\DfoVibration_OLD\数据分析结果\sa_global4_result.txt"
f = open(OUT_PATH, "w", encoding="utf-8", errors="replace")

def w(*args):
    print(*args, file=f)

def decomp_filtered(ea, label, glob_filter=True, max_ctx=3):
    w(f"----- {label} @ {ea:#x} -----")
    try:
        cf = ida_hexrays.decompile(ea)
        txt = str(cf)
        lines = txt.splitlines()
        if len(txt) > 12000:
            w(f"[large: {len(txt)} chars, global-context filtered]")
            emitted = set()
            for i, ln in enumerate(lines):
                if re.search(r"(?:dword|flt|off|byte|word|qword|unk)_[0-9A-Fa-f]{4,}", ln):
                    for j in range(max(0, i - max_ctx), min(len(lines), i + max_ctx + 1)):
                        if j in emitted:
                            continue
                        emitted.add(j)
                        w(f"{j:4d}: {lines[j]}")
        else:
            w(txt)
    except Exception as e:
        w(f"decompile FAIL: {e}")
    w("")

w("===== 1. sub_9054C0 (主管理器访问器) =====")
decomp_filtered(0x9054C0, "sub_9054C0")

w("===== 2. sub_75F280 (怪物列表加载 Monster.lst) =====")
decomp_filtered(0x75F280, "sub_75F280")

w("===== 3. sub_4356D0 callers (boot init chain) =====")
try:
    xr = list(idautils.XrefsTo(0x4356D0))
except Exception:
    xr = []
w(f"xrefs={len(xr)}")
for x in xr[:15]:
    fn = idc.get_func_name(x.frm) or "?"
    w(f"   ref @{x.frm:#x} type={x.type} in {fn}")

w("")
w("===== 4. 全局频率 TOP（sub_75F280 + sub_9054C0 合并）候选 =====")
cnt = collections.Counter()
for ea, label in [(0x75F280, "75F280"), (0x9054C0, "9054C0")]:
    try:
        cf = ida_hexrays.decompile(ea)
        txt = str(cf)
        for m in re.finditer(r"\b(?:dword|flt|off|byte|word|qword|unk)_([0-9A-Fa-f]{4,})", txt):
            cnt[m.group(1).upper()] += 1
    except Exception:
        pass
for g, n in cnt.most_common(60):
    w(f"{g} {n}")

f.close()
print("DONE sa_global4")
idc.qexit(0)