"""Build a field data dictionary from the parsed script corpus.

For every field name in every family this records what the corpus actually
shows: how many files use it, the value arity, the observed types, the numeric
range or the most common values, and — for `<N::key>` string-table references —
the resolved text from the localisation tables.

The output is observation, not inference: it says what the field *contains*
in this build, not what the game does with it.
"""
from __future__ import annotations
import os, json, glob, collections, re, sys

W = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re"
PARSED = os.path.join(W, "out", "pvf_parsed")
OUT = os.path.join(W, "docs", "formats", "field-dictionary.md")

FAMILIES = [
    ("equipment", "equipment.json", "装备 `.equ`"),
    ("items", "items.json", "可堆叠物品 `.stk`"),
    ("skills", "skills.json", "技能 `.skl`"),
    ("quests", "quests.json", "任务 `.qst`"),
    ("monsters", "monsters.json", "怪物 `.mob`"),
    ("maps", "maps.json", "地图 `.map`"),
    ("dungeons", "dungeons.json", "地下城 `.dgn`"),
    ("etc", "etc.json", "配置 `.etc` / `.lst`"),
    ("attacks", "attacks.json", "攻击判定 `.atk`"),
    ("actions", "actions.json", "动作 `.act`"),
    ("keys", "keys.json", "AI 按键 `.key`"),
    ("objects", "objects.json", "场景对象 `.obj`"),
    ("aiscripts", "aiscripts.json", "AI 脚本 `.ai` / `.aic`"),
    ("tiles", "tiles.json", "图块 `.til`"),
]

REF = re.compile(r"^<(\d+)::(.+)>$")


def load_strings():
    tables = {}
    for p in glob.glob(os.path.join(PARSED, "strings-*.json")):
        lang = os.path.basename(p)[len("strings-"):-len(".json")]
        tables[lang] = json.load(open(p, encoding="utf-8"))
    return tables


def resolve(ref: str, tables) -> str:
    m = REF.match(ref)
    if not m:
        return ref
    key = m.group(2)
    for lang in ("chn", "kor", "jpn"):
        for table in tables.get(lang, {}).values():
            if key in table:
                return f"{table[key]}"
    return ref


def vtype(v):
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, int):
        return "int"
    if isinstance(v, float):
        return "float"
    if isinstance(v, str):
        return "ref" if REF.match(v) else "str"
    return "other"


def main():
    tables = load_strings()
    lines = ["# 脚本字段数据字典", "",
             "> 由 `tools/field_dictionary.py` 从 `out/pvf_parsed/*.json` 全量统计生成。",
             "> 这里记录的是**观测**：字段在本版本数据里实际装的是什么（个数、类型、取值域、",
             "> 最常见取值、字符串表解析结果），**不是**推断它的游戏含义。", ""]
    for fam, fname, label in FAMILIES:
        path = os.path.join(PARSED, fname)
        if not os.path.exists(path):
            continue
        data = json.load(open(path, encoding="utf-8"))
        stats = {}
        for rel, fields in data.items():
            if not isinstance(fields, dict):
                continue
            for key, occ in fields.items():
                if not isinstance(occ, list):
                    continue
                s = stats.setdefault(key, {"files": 0, "arity": collections.Counter(),
                                           "types": collections.Counter(),
                                           "numbers": [], "values": collections.Counter(),
                                           "sample": None})
                s["files"] += 1
                for inst in occ[:1]:
                    if isinstance(inst, dict):
                        vals = inst.get("_values") or []
                    elif isinstance(inst, list):
                        vals = inst
                    else:
                        continue
                    s["arity"][len(vals)] += 1
                    for v in vals:
                        s["types"][vtype(v)] += 1
                        if isinstance(v, (int, float)) and not isinstance(v, bool):
                            s["numbers"].append(v)
                        elif isinstance(v, str):
                            s["values"][v[:48]] += 1
                            if s["sample"] is None and REF.match(v):
                                s["sample"] = resolve(v, tables)
        lines += [f"## {label}（{len(data):,} 个文件，{len(stats)} 个字段）", "",
                  "| 字段 | 文件数 | 值个数 | 类型 | 取值域 / 最常见取值 |",
                  "|---|---|---|---|---|"]
        for key, s in sorted(stats.items(), key=lambda kv: -kv[1]["files"]):
            arity = ",".join(str(a) for a, _ in s["arity"].most_common(3))
            types = "/".join(t for t, _ in s["types"].most_common(3))
            if s["numbers"]:
                nums = s["numbers"]
                lo, hi = min(nums), max(nums)
                distinct = len(set(nums))
                rng = f"{lo:g} … {hi:g}（{distinct:,} 个不同值）"
            elif s["values"]:
                rng = "、".join(f"`{v}`" for v, _ in s["values"].most_common(3))
            else:
                rng = "—"
            extra = f"<br>例：`{s['sample']}`" if s["sample"] else ""
            lines.append(f"| `{key}` | {s['files']:,} | {arity} | {types} | {rng}{extra} |")
        lines.append("")
        print(f"{fam}: {len(data):,} files, {len(stats)} fields")

    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("written", OUT)


main()
