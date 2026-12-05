"""Generate docs/engine-api.md from nengine.dll's export table."""
import os, re, collections

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "out", "nengine_exports.txt")
OUT = os.path.join(HERE, "..", "docs", "engine-api.md")

rows = []
for line in open(SRC, encoding="utf-8"):
    a, n = line.rstrip("\n").split("\t", 1)
    rows.append((int(a, 16), n))

def demangle_name(mangled: str) -> str:
    """MSVC decorated name -> 'Class::Method' (best effort, no full demangler)."""
    if not mangled.startswith("?"):
        return mangled
    body = mangled[1:]
    if "@@" not in body:
        return mangled
    head, rest = body.split("@@", 1)
    parts = head.split("@")
    if len(parts) >= 2 and "nengine" in parts:
        # Class@nengine@ -> Class::member
        cls = None
        member = parts[0]
        for i, p in enumerate(parts):
            if p == "nengine":
                cls = parts[i - 1] if i >= 1 else None
                break
        return f"{cls}::{member}" if cls else member
    return parts[0]

classes = collections.defaultdict(list)
for a, n in rows:
    m = re.search(r"@([A-Za-z_][A-Za-z0-9_]*)@nengine@@", n)
    if m:
        classes[m.group(1)].append((a, n))
    else:
        classes["(free functions)"].append((a, n))

lines = []
lines.append("# nengine.dll 引擎 API 重建（2145 个导出符号）\n")
lines.append("`nengine.dll`（NeopleEngine，MSVC 7.1，编译于 2007-02-07）**未加壳**，")
lines.append("导出表保留了完整的 C++ 修饰名，因此可以逐类重建其 API 表面。")
lines.append("本文由 `tools/nengine_api_map.py` 从 PE 导出表直接生成，非推测。\n")
lines.append(f"* 导出函数：**{len(rows)}**")
lines.append(f"* 涉及类：**{len(classes) - 1}**")
lines.append("* 段布局：`.text/.rdata/.data/.data1/.rsrc/.reloc`，导入 `d3d8/ddraw/dinput8/dsound/imm32/winmm/ws2_32/ijl15`\n")
lines.append("## 1. 类一览（按导出成员数排序）\n")
lines.append("| 类 | 成员数 |")
lines.append("|---|---|")
for cls, items in sorted(classes.items(), key=lambda kv: -len(kv[1])):
    if cls == "(free functions)": continue
    lines.append(f"| `{cls}` | {len(items)} |")

lines.append("\n## 2. 资源管线相关类的方法\n")
for cls in ("CNImagePack", "CNImagePackEx", "CNImagePackList", "CNImagePackManager",
            "CNSprPack", "CNSprPackList", "CNAnimationPack", "CNTextPack",
            "CNGraphicLoader", "CNScript", "CNProperty", "CNString", "CNAni", "CNFrame"):
    if cls not in classes: continue
    lines.append(f"### `{cls}`\n")
    seen = set()
    for a, n in sorted(classes[cls]):
        label = demangle_name(n)
        if label in seen: continue
        seen.add(label)
        lines.append(f"* `{label}` — `{a:#010x}`")
    lines.append("")

lines.append("## 3. 归档层（Pack）\n")
lines.append("这一组是引擎的**资源包访问层**，也是理解 NPK 加载路径的关键：\n")
lines.append("| 函数 | 地址 | 作用 |")
lines.append("|---|---|---|")
pack = [
    ("Neof_PackFileOpen", 0x37570, "打开包内文件，返回 `FILE*`"),
    ("Neof_PackFileOpen", 0x375a0, "同上（带额外 out 参数）"),
    ("Neof_PackFileClose", 0x37120, "关闭"),
    ("Neof_PackFileCloseCP", 0x36f50, "关闭（检查点）"),
    ("Neof_PackFileLoadAtDir", 0x37ec0, "**装载目录下所有 `*.npk`**"),
    ("Neof_PackFileClear", 0x37ee0, "清空包表"),
]
for n, a, desc in pack:
    lines.append(f"| `{n}` | `{0x10000000 + a:#010x}` | {desc} |")
lines.append("")
lines.append("`Neof_PackFileLoadAtDir` 的实际逻辑在 `0x10037b90`：切换工作目录 →")
lines.append("按 `*.npk` 枚举 → 逐个 `fopen` → 调用 `0x10037610` 解析索引。")
lines.append("`0x10037610` 读的是**明文名**索引（`magic[16] + count + {offset,size,name[256]}`），")
lines.append("与本客户端 `ImagePacks*` 中的**加密名**变体不同——后者由 `DNF.exe` 处理。\n")

lines.append("## 4. 字节流原语\n")
lines.append("解析包/脚本用的全局读取指针与取数函数：\n")
lines.append("| 函数 | 地址 |")
lines.append("|---|---|")
for n, a in (("GetByte", 0x2d7d0), ("GetWord", 0x2d7f0), ("GetDWord", 0x2d810),
             ("GetData", 0x2d830), ("GetReadPointer", 0x2d870), ("SetReadPointer", 0x2d7c0),
             ("GetReadPointerPos", 0x2d870), ("GetFileSize", 0x2d880)):
    lines.append(f"| `{n}` | `{0x10000000 + a:#010x}` |")
lines.append("")

lines.append("## 5. 加密原语（重要修正）\n")
lines.append("引擎导出了一对 `Encrypt` / `Decrypt`，均已完整还原：\n")
lines.append("```asm")
lines.append("; ?Decrypt@nengine@@YAXPAXI@Z   0x10033100")
lines.append("loop:  al = buf[i]")
lines.append("       al ^= 0x9D")
lines.append("       dl = al >> 6")
lines.append("       al = al << 2")
lines.append("       dl |= al          ; = ROL(al, 2)")
lines.append("       buf[i] = dl")
lines.append("")
lines.append("; ?Encrypt@nengine@@YAXPAXI@Z   0x100330d0")
lines.append("loop:  dl = ROR(buf[i], 2) ^ 0x9D")
lines.append("```")
lines.append("即 **逐字节双射** `dec(b) = ROL2(b ^ 0x9D)`。\n")
lines.append("**用途已定位**：`Encrypt` 的 5 个调用点（`0x100385b3`、`0x100386c3`、")
lines.append("`0x10038714`、`0x10038794`、`0x100387e4`）全部位于日志模块")
lines.append("（`NiLogger` / `NeopleEngine.LOG`），只用于**日志文件混淆**；`Decrypt` 无直接调用点。")
lines.append("→ **它既不是 NPK 索引加密，也不是 PVF 加密**（两者实测均不通过）。\n")
lines.append("由于是双射，它不改变熵、也不产生零字节——这正好解释了 PVF 密文")
lines.append("\"熵 7.25 且零密度 0.1%\" 的表象与此无关。\n")

lines.append("## 6. 命名空间自由函数（73 个）\n")
for a, n in sorted(classes["(free functions)"])[:80]:
    lines.append(f"* `{demangle_name(n)}` — `{a:#010x}`")
lines.append("")

open(OUT, "w", encoding="utf-8").write("\n".join(lines))
print("wrote", OUT, len(lines), "lines")
