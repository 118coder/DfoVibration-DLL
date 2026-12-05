"""Generate docs/opcodes.md from the official enum dump.

Source: server/_probe/gate_20261106/noti_names.json (from the official 70S2A3
df_game_r.exe `ENUM_NOTIPACKET_*` / `ENUM_CMDPACKET_*` symbol order), and the
25-entry gate blacklist measured live in the 5.382 client (FINDINGS.md §20).
"""
from __future__ import annotations
import json, os

SRC = r"<USERPROFILE>\Desktop\70S2A3-交付-20261109\server\_probe\gate_20261106\noti_names.json"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\docs\opcodes.md"

# Live-measured in the 5.382 client: gate returns 0 (dropped) for exactly these.
BLACK = {2, 3, 4, 9, 13, 14, 15, 19, 21, 27, 28, 29, 31, 32, 33, 34, 35, 37, 38, 40, 65, 76, 83, 85, 127}


def main():
    d = json.load(open(SRC, encoding="utf-8"))
    noti = d["noti"]
    cmd = d["cmd"]
    # last entries are stray strings caught by the string scan, not enum members
    while noti and not (noti[-1].isupper() or noti[-1].replace("_", "").isalnum()):
        noti.pop()
    while cmd and not cmd[-1].replace("_", "").replace(" ", "").isalnum():
        cmd.pop()

    lines = [
        "# 包名总表（官方服务端枚举）",
        "",
        "> 来源：官方 70S2A3 服务端 `df_game_r.exe`（36,360,954 B，未 strip）里",
        "> `ENUM_NOTIPACKET_*` / `ENUM_CMDPACKET_*` 的**符号顺序**当 opcode 索引抽出。",
        "> 抽取工具：`server/_probe/enum_dump.py`，结果 `_probe/gate_20261106/noti_names.json`。",
        "> 这是 **opcode → 官方名字**的唯一可靠来源：5.382 客户端自己的名字表",
        "> （`0x1538CB8` / `0x15392B8`）在本 build 里**字符串被抹成空白**，运行时也读不到。",
        "",
        "## 数量",
        "",
        f"| 类别 | 条目数 |",
        f"|---|---|",
        f"| noti（class 0，服务端→客户端） | {len(noti)} |",
        f"| cmd（class 1，客户端→服务端） | {len(cmd)} |",
        "",
        "## ⛔ 门控黑名单（25 项）",
        "",
        "5.382 客户端的分发器有一道门控（`0xE87AF0` → `[0x1ABCA7C]->[0xC]->vtable[0x40](opcode)`），",
        "在**活进程里对全部 65,536 个 opcode 逐一调用**实测：放行 65511、拒绝 25。",
        "这 25 个包**永远进不到分发函数** `0x43D660`，与包体内容、前导包、握手都无关。",
        "",
        "| op | 官方名 | 含义（推断） |",
        "|---|---|---|",
    ]
    gloss = {
        2: "用户信息容器（subtype 2 = 角色列表）",
        3: "角色状态", 4: "体力值", 9: "队伍信息",
        13: "道具列表", 14: "道具列表更新", 15: "交易道具变更",
        19: "技能信息", 21: "可接受任务列表",
        27: "开始游戏", 28: "副本信息", 29: "开始地图",
        31: "允许通关", 32: "死亡状态", 33: "通关失败",
        34: "战斗结果", 35: "通关奖励", 37: "经验", 38: "怪物死亡",
        40: "掉落道具", 65: "跨频道消息", 76: "上交税金",
        83: "私商店铺道具", 85: "私商店铺信息", 127: "公会成员信息",
    }
    for op in sorted(BLACK):
        name = noti[op] if op < len(noti) else "?"
        lines.append(f"| **{op}** | `{name}` | {gloss.get(op, '')} |")
    lines += [
        "",
        "> 规律：被拒的全是**「状态文档」类**（角色/道具/技能/任务/副本进度/经验/结算/掉落），",
        "> 放行的则基本是事件与通知类。这说明官方环境里这些包需要某种「信任握手」先建立，",
        "> 而我们造出来的会话里门控恒为常量（同会话、跨会话、发 roster 前后、发 noti0 之后都一致）。",
        "> 绕过办法：`0x414419` 的 `jne` 改成 6 个 `NOP`（FORCE_GATE，只改进程内存）。",
        "",
        "## 全表",
        "",
        "「⛔」= 在该类下被门控拒绝。noti 与 cmd 是**两套独立编号**，同号不同义。",
        "",
        "| op | noti（class 0） | | cmd（class 1） | |",
        "|---|---|---|---|---|",
    ]
    n = max(len(noti), len(cmd))
    for i in range(n):
        nn = noti[i] if i < len(noti) else ""
        cc = cmd[i] if i < len(cmd) else ""
        nb = "⛔" if i in BLACK and nn else ""
        cb = "⛔" if i in BLACK and cc else ""
        lines.append(f"| {i} | `{nn}` | {nb} | `{cc}` | {cb} |")
    lines += [
        "",
        "## 命名更正（重要）",
        "",
        "| 说法 | 更正 |",
        "|---|---|",
        "| noti1 = 角色列表 | **noti1 = CHANNELINFO**（频道/会话初始化） |",
        "| noti2 = 角色列表 | **noti2 = USERINFO**，是个**容器**；subtype 2 才是角色列表 |",
        "| noti0 = 心跳 | **noti0 = CHECK_CONNECTION**，客户端会回 `cmd0` |",
        "| — | **cmd8 = GET_USERINFO**（客户端发 `ff ff 02 00 …`） |",
        "| 563 项里有 CHARACTER_LIST | **没有**。最接近的是 `CHARACTER_OPTION`(390) / `CHARACTER_STATUS`(402) |",
        "",
        "## 与客户端实现的对应",
        "",
        "| 事实 | 证据 |",
        "|---|---|",
        "| noti 处理函数表 `0x153BD70`，383 项、步长 4 | 活进程 dump，306 已装 + 77 个 `ret` 桩 |",
        "| 运行时由 `0x43D520` 注册 | `mov [eax*4+0x153BD70], ecx` |",
        "| noti2 handler `0x460FF0` 是 2525 行的 subtype 分发 | 与「USERINFO 是容器」一致 |",
        "| cmd 包不走查表 | 疑似 switch 分发，未实证 |",
        "",
        "详见 `docs/client-dispatch.md`。",
    ]
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"noti={len(noti)} cmd={len(cmd)} black={len(BLACK)} -> {OUT}")


main()
