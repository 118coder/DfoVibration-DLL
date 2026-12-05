# sa_global3.py — 第三轮：锚点语义确认
#  1. 精确写/读分离（get_operand_value 判定目标操作数）for 4 个热全局
#  2. 反编译 sub_475E30（AOB: mov [reg+0x524],reg 命中点所在函数）→ 评分/结算锚
#  3. 反编译 sub_4086F0（'[dungeon index]' 唯一引用者）→ 当前关卡索引锚
#  4. 反编译 sub_4356D0（'Dungeon.lst' 加载器）→ 副本列表全局锚
import re
import collections

import ida_ida
import ida_bytes
import ida_hexrays
import ida_segment
import idautils
import idc

OUT_PATH = r"E:\LX\DfoVibration_OLD\数据分析结果\sa_global3_result.txt"
f = open(OUT_PATH, "w", encoding="utf-8", errors="replace")

def w(*args):
    print(*args, file=f)

HOT = {"BF163C": 0xBF163C, "B75A14": 0xB75A14, "B5B380": 0xB5B380,
       "B5DC68": 0xB5DC68, "BEF7D0": 0xBEF7D0}

w("===== 1. EXACT write/read split via operand values =====")
for name, ea in HOT.items():
    try:
        xrefs = list(idautils.XrefsTo(ea))
    except Exception:
        xrefs = []
    writes = []
    reads = []
    other = []
    for x in xrefs:
        if x.type in (idc.fl_CN, idc.fl_CF):  # code xref
            frm = x.frm
            is_write = False
            for opn in (0, 1, 2):
                try:
                    v = idc.get_operand_value(frm, opn)
                except Exception:
                    v = idc.BADADDR
                if v == ea:
                    # 目标操作数 = 操作数0；mov dword_X, r 是写；cmp/push(add) 是读
                    if opn == 0:
                        is_write = True
                    else:
                        is_write = False
            if is_write:
                writes.append(frm)
            else:
                reads.append(frm)
        else:
            other.append(x)
    w(f"{name} xrefs={len(xrefs)} writes={len(writes)} reads={len(reads)} data/other={len(other)}")
    writefuncs = collections.Counter()
    for frm in writes:
        fn = idc.get_func_name(frm) or "?"
        writefuncs[fn] += 1
    for fn, n in writefuncs.most_common(12):
        w(f"   WRITER {fn} x{n}")
    # 也列出 reads 的抽样函数
    readfuncs = collections.Counter()
    for frm in reads:
        fn = idc.get_func_name(frm) or "?"
        readfuncs[fn] += 1
    w(f"   (reader funcs top5: {', '.join(f'{fn}x{n}' for fn, n in readfuncs.most_common(5))})")

w("")
w("===== 2. sub_475E30 (AOB hit) decompile: score/rank anchor =====")
try:
    cf = ida_hexrays.decompile(0x475E30)
    txt = str(cf)
    w(f"[{len(txt)} chars]")
    # 输出含全局的行 + 写入 0x524 附近的上下文（整函数输出，可能较大但可检索）
    w(txt)
except Exception as e:
    w(f"DECOMPILE FAIL: {e}")

w("")
w("===== 2b. AOB 命中点指令上下文 disasm =====")
for ea in (0x476850 - 0x20, 0x476850):
    for i in range(0x20):
        try:
            ln = idc.generate_disasm_line(ea + i, 0)
        except Exception:
            ln = ""
        if ln:
            mark = " <<<" if ea + i == 0x476850 else ""
            w(f"0x{ea + i:X}: {ln}{mark}")

w("")
w("===== 3. sub_4086F0 ('[dungeon index]') decompile =====")
try:
    cf = ida_hexrays.decompile(0x4086F0)
    txt = str(cf)
    w(f"[{len(txt)} chars]")
    lines = txt.splitlines()
    for i, ln in enumerate(lines):
        if re.search(r"(?:dword|flt|off|byte|word|qword|unk)_[0-9A-Fa-f]+", ln) or "dungeon" in ln.lower():
            for j in range(max(0, i - 2), min(len(lines), i + 3)):
                if j < 0:
                    continue
                w(f"{j:4d}: {lines[j]}")
except Exception as e:
    w(f"DECOMPILE FAIL: {e}")

w("")
w("===== 4. sub_4356D0 ('Dungeon.lst' loader) decompile: dungeon-list/stage global =====")
try:
    cf = ida_hexrays.decompile(0x4356D0)
    txt = str(cf)
    w(f"[{len(txt)} chars]")
    lines = txt.splitlines()
    for i, ln in enumerate(lines):
        if re.search(r"(?:dword|flt|off|byte|word|qword|unk)_[0-9A-Fa-f]+", ln):
            for j in range(max(0, i - 2), min(len(lines), i + 3)):
                w(f"{j:4d}: {lines[j]}")
except Exception as e:
    w(f"DECOMPILE FAIL: {e}")

f.close()
print("DONE sa_global3")
idc.qexit(0)