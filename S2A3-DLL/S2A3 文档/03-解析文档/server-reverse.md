# 服务端逆向：`df_game_r` 没加壳（第 41 轮）

> **这一节推翻了之前的一个关键限制。**
>
> 之前把"战斗公式拿不到"归因于客户端 VMP。这个归因只对了一半：
> **客户端确实不做伤害裁决，公式在服务端**——而服务端二进制**没有加壳**。

---

## 1. 结论先行

| 项 | 结果 |
|---|---|
| `df_game_r.exe`（台服 Windows 版） | **未加壳**：6 个标准节，无 `.vmp0`/`.themida`/`.upx`，`.text` 熵 6.46（加壳通常 ≥7.9） |
| 架构 | PE32+ / x64，ImageBase `0x140000000`，6 节（`.text` 4.8 MB / `.rdata` 1.7 MB / `.data` / `.pdata` / `.rsrc` / `.reloc`） |
| 配套符号 | **`df_game_r.map`（13.3 MB）**：92,457 个符号，含 MSVC 修饰名 + 绝对地址 + 所属 `.obj` |
| `.pdata` | 196,656 B → **16,388 个函数**，给出每个函数的精确起止地址 |

于是**伤害公式不需要脱壳就能读**。

## 2. `.map` 里的伤害管线（符号名实证）

这些符号直接出现在 map 里，都在 `SDCLink.obj` / `Dispatchers.obj`：

| 符号 | 含义 |
|---|---|
| `?computeHpDamageSDC@@YAHPEAVSTComputeDamageVariable@@PEAX1@Z` | **HP 伤害计算**（返回 int） |
| `?checkIsCriticalSDC@@YA_NPEAVSTComputeDamageVariable@@PEAMPEAI@Z` | **暴击判定**（`float*` + `uint*` 双出参） |
| `?getDamageInflict@@YAMPEAVSTComputeDamageVariable@@PEAX@Z` | **伤害值**（返回 float） |
| `?getDamageInflictCreature@@YAMPEAVSTComputeDamageVariable@@@Z` | 对生物 |
| `?getDamageInflictCollisionObject@@YAMPEAVSTComputeDamageVariable@@PEAX@Z` | 对碰撞体 |
| `?getDefenseRateDamager@@YAXAEAM0PEAVSTComputeDamageVariable@@PEAX@Z` | **防御率**（两个 `float&` 出参） |
| `?getComputeDamageBasisLevelAttacker@@YAHPEAVSTComputeDamageVariable@@_N@Z` | 攻方基准等级 |
| `?isValidAttackInfoElement@@YA_NPEAVSTComputeDamageVariable@@H@Z` | 元素有效性 |
| `?addMonsterDamage@CTraceMobDieHack@@…` | 怪物伤害统计（反外挂） |
| `BLEEDING_DAMAGE_IN_ACTION_RATE` / `BLEEDING_DAMAGE_TERM` | 出血伤害常量（数据段） |

关键线索：`STComputeDamageVariable` 是**伤害计算上下文结构**，几乎所有函数都以它为首参。

## 3. 坑：这份 exe 与 map 不是同一次链接

| 证据 | 值 |
|---|---|
| map 记录的时间戳 | `0x6AD54F0F`（2026-10-19 06:58:23） |
| exe 的 `TimeDateStamp` | `0x6AD5549C`（晚 1,421 秒） |
| 直接按 map 地址反汇编 | `checkIsCriticalSDC@0x1400F97B0` 落在**函数尾部**；真实函数起点在 `0xF967C` |

**所以 map 的地址不能直接用**。三份拷贝（Desktop / `E:\70taifuyuanban` / `E:\台服windows服务端`）的 exe 时间戳完全一致，都是这一版。

## 4. 可用的定位方法（已跑通）

地址不可信 → **用符号名去反查字符串，再用字符串 xref 定位真实函数**。

### 4.1 步骤

1. 从 map 里取 MSVC 字符串常量的装饰名，解出字面量
   （`??_C@_0BF@EABDEEDG@?$FLmodule?5damage?5rate?$FN@` → `[module damage rate]`，
   其中 `?$FL`=`[`、`?5`=空格、`?$FN`=`]`）；
2. 在 `.rdata` 里找到该字面量 → 得到 VA；
3. **按 `.pdata` 的函数边界逐函数解码**（线性扫描在 x64 上会失步：
   实测 400 KB 只解出 20,092 条指令 ≈ 19.9 B/指令，而真实 x64 约 4 B/指令）；
4. 找 RIP 相对操作数解析到该 VA 的指令 → 所在函数即目标。

### 4.2 实测结果

```
函数（来自 .pdata）: 16,388
字符串 '[module damage rate]' 命中 1 处: 0x00000001404F19F0
引用该字符串的函数: 1 个
  函数 0x00000001403E2E90  引用点 0x00000001403E3FFB  lea rdx, [rip + 0x10d9ee]
```

`0x1403E2E90` 反汇编确认是**完整合法的 x64 函数**：

```asm
mov  rax, rsp
mov  qword ptr [rax+0x18], rbx
push rbp / rsi / rdi / r12 / r13 / r14 / r15
lea  rbp, [rax-0x328]
sub  rsp, 0x3f0                 ; 大栈帧
movaps [rax-0x48], xmm6 … xmm9  ; 保存浮点寄存器
mov  rax, [rip+0x2b0c77]
xor  rax, rsp                   ; 栈 cookie
```

栈帧近 2 KB、保存 4 个 xmm 寄存器——是典型的重数值计算函数。

## 5. 工具（本轮新增）

| 工具 | 用途 |
|---|---|
| `pe_disasm2.py` | **PE32/PE32+ 自动识别**的 capstone 反汇编；支持 `PE_SYMS` 指向 `.map` 或导出表，可用 VA/RVA/符号名 |
| `pe_fn_xref.py` | 按 `.pdata` 函数边界解码，定位引用某字符串的函数 |
| `pe_map_align.py` | 用函数序言命中率判断 `.map` 与某个 exe 是否同一次构建 |

用法：

```powershell
$env:PE_TARGET='…\df_game_r.exe'
$env:PE_SYMS='…\df_game_r.map'
<python> tools/pe_fn_xref.py --string "[module damage rate]"
<python> tools/pe_disasm2.py 0x1403E2E90
```

## 6. 已定位的伤害相关函数（第 42 轮）

用 `pe_find_funcs.py`（`.pdata` 逐函数解码 + 字符串 xref）扫全部 16,388 个函数，
筛出 21 个引用 "damage" 字符串的函数：

| 函数 | 引用字符串数 | 实测结论 |
|---|---|---|
| `0x140274A30` | 11 | ⚠️ **不是公式**：19,385 B，是**脚本字段注册表**（`[HP MAX]` `[physical attack]` `[fire resistance]` … 全套字段名） |
| `0x14027AB80` | 4 | ⚠️ 同上：16,740 B，是**脚本关键字表**（`[consume item]` `[buff]` `[summon monster]` … 加 `../RDARScriptItem.cpp`） |
| `0x14027ECF0` | 1 | `[check damage]`，未展开 |
| `0x140308A30` | 4 | `[damage action 1/2]`、`[attack damage rate]` |
| `0x140356600` | 12 | `[human damage rate]`、`[fort damage rate]`、`[monster damage rate]` |
| `0x1403E2E90` | 5 | `[module damage rate]`、`[damage motion 1/2]`（栈帧 0x3f0、保存 xmm6–9，重计算） |
| `0x1403E5A00` | 6 | `[damage motion 1/2]` |
| `0x1403E0723` | 2 | `[physical absolute damage]`、`[magical absolute damage]` |
| `0x140285C80` | 1 | `[genuine damage upgrade]` |
| `0x1402D2720` | 1 | `[damaged equipment ratio]` |
| `0x14007D560` / `0x14007D860` / `0x14007DA69` | — | `Dispatcher_SDC_*_Damage_Check` 族 |

### 6.1 两个负结果（重要，避免重复劳动）

1. **"引用最多伤害字符串的函数 = 主公式" 是错的。**
   `0x140274A30` / `0x14027AB80` 是**脚本解析用的字符串表**，不是数学。
   判据：它们引用的是**全套** `[xxx]` 标签（连 `[then]` `[multiple then]` 都在），
   并带 `../RDARScriptItem.cpp` 这类源文件名。

2. **伤害分发器调用的不是伤害数学。**
   `0x14007D560` 调 `0x1400F9CF0` / `0x1400F9D80`，反汇编是
   **红黑树查找 + 计数器自增**（`cmp byte [rax+0x19],0` / `add dword [rbx+0x4c],ebp`），
   不是浮点运算。

### 6.2 为什么字符串 xref 找不到真正的公式函数

公式函数不引用任何独特字符串——它读的是 **`STComputeDamageVariable` 结构体**。
字符串 xref 只能找到"打印/写日志/解析脚本"的那一层。

## 7. 副产品：服务端的**权威字段表**

`0x140274A30` 虽然不参与计算，但它把服务端认识的**全部字段名**按顺序列了出来，
这本身就是 `combat-data.md` 的官方对照表：

```
[HP MAX] [HP MAX rate] [MP MAX] [MP MAX rate]
[physical attack] [physical defense] [magical attack] [magical defense]
[equipment physical attack] [equipment physical defense]
[equipment magical attack] [equipment magical defense]
[additional effect index] [recovery status] [separate attack] [separate rate]
[physical absolute damage] [physical damage reduce] [physical absolute defense]
[magical absolute damage] [magical damage reduce] [magical absolute defense]
[fire resistance] [water resistance] [dark resistance] [light resistance]
[all elemental resistance] [slow resistance] [freeze resistance] [poison resistance]
[stun resistance] [curse resistance] [blind resistance] [lightning resistance]
[stone resistance] [sleep resistance] [burn resistance] [weapon break resistance]
[bleeding resistance] [all activestatus resistance] [piercing resistance]
[stuck resistance] [confuse resistance] [hold resistance] [armor break resistance]
[inventory limit] [HP regen speed] [MP regen speed] [MP regen speed rate]
[move speed] [x move dash speed] [y move dash speed] [attack speed] [cast speed] …
```

> 这份顺序大概率就是 `STComputeDamageVariable` 的槽位顺序（未证实）。

## 8. 下一步：用"函数尺寸序列对齐"给全部地址命名

字符串 xref 走到了极限。更彻底的办法是利用 **map 的函数顺序 + 尺寸**：

1. map 按地址升序列出**每个函数的 Length**（`0001:000031c0 00472e50H .text$mn` 这类段表 + 每个符号行）；
2. `.pdata` 给出 exe 里 **16,388 个函数的精确起止地址**，可算尺寸；
3. 两条**尺寸序列**用序列对齐（LCS / diff）匹配；
4. 对齐上的位置即可把 map 里的**符号名**赋给 exe 里的地址。

这样能一次性拿到全部函数名，不依赖字符串。

> 已知的可用工具：`pe_map_align.py`（判断 map 与 exe 是否同一次构建）、
> `pe_fn_xref.py`（按 `.pdata` 定位字符串引用者）、`pe_find_funcs.py`（批量版）。

## 9. 这一步与其它文档的关系

---

## 单机链路跑通：自检 192/192 全绿（第 50 轮）

目标是"只专注单机跑通"，因此先量现有实现，再修断点。

### 起点：自检直接崩溃

```
dnf/dungeon.py:1035  if self.n29count >= 0:
AttributeError: 'DungeonSession' object has no attribute 'n29count'
```

`n29count` 是"强制 noti29 怪物条数"的实验开关，默认 `-1`（按 PVF 实际生成），
但它只在**配置块**里赋值（`dungeon.py:1267`、`:1502-1506`），
`DungeonSession.__init__` 漏了默认值。

后果：只要配置未应用，`select_dungeon` 第一次读它就抛异常，**副本地形完全进不去**。

修复：在 `__init__` 补 `self.n29count = -1`。

### 第二层：自检脚本过期（不是服务端 bug）

修完崩溃后出现 4 个 FAIL，且失败包体是 `d6d2d6d2…` 这种填充值——
典型的**流加密失步**。

对照服务端日志发现进教程时实际发了 **3 个包**：

```
SENT tutorial-udp-host-noti26   opcode=26
SENT tutorial-start-noti27      opcode=27
SENT tutorial-own-character-noti2 opcode=2   198 字节
```

而自检是**逐包定点读取**，只读前两个 → 残留的 noti2 让后续全部错位一位。

修复：`selftest.py` 的 e2e 与 tutorial 两处，在 noti27 之后各补一次 noti2 消费。

### 结果

```
192 passed, 0 failed
```

覆盖范围（自检自身声明的 7 项）：

| # | 范围 |
|---|---|
| 1 | 入口服 0x0B/0x05/0x09/0x11 全链路（时间戳密钥、AES、zlib） |
| 2 | 频道列表的频道名/IP/端口 |
| 3 | 游戏服 465 字节 CHANNELINFO |
| 4 | LOGIN → 79 字节回包（AES 可解） |
| 5 | 角色列表 → 47 字节回包（zlib + Blowfish 可解） |
| 6 | 地下城 Script.pvf 解析、地图/怪物/掉落表、noti28/29/38/39/40 |
| 7 | 地下城完整链路 cmd16 → cmd16/28/29 → cmd40 → noti30 → cmd42 → noti38 → cmd46 → noti39 → cmd48 → noti29 |

外加：教程全流程、任务载体（op99-102）、邮件、退出。

### 判断

单机链路**不是"勉强能跑"，是有 192 项协议级断言支撑的通过状态**。

之前"能进游戏、能走动"是客户端行为观察；现在补上了服务端侧逐包校验，
两侧证据方向不同、互相独立，结论才可靠。

---

## 真机进副本：卡在选图界面的根因与修复（第 51 轮）

自检 192 项全绿之后，第一次用真客户端进副本 → **点副本后一直退回选图界面**。

### 现象与证据

| 来源 | 内容 |
|---|---|
| 截图 | 停在 "Arad continent" 世界地图 = 选图界面 |
| 日志 | `op236 stage=0x001c` → **同一毫秒** `SENT finish-loading-noti30` |
| 配置注释 | 「0x1c 当场回 noti30 会让客户端**退回选图**」（11-01 11:19 实测） |
| 配置值 | `n30=1c` —— 正是这种写法 |

`n30` 原本只有三个取值：`297`（等 op297）、`1c`（0x1c 立刻发）、`both`。
前两个都没用——当时统计全日志 **op297/op40 各 0 次**，以为客户端从不发这两个包。

### 真正的机制（关键纠正）

**不是客户端不发 op40，是它根本没机会发。**

服务端在 0x1c 同一毫秒回 noti30 → 客户端判定"载入未完成却收到完成"→ 中断载入、
退回选图 → 永远走不到"载入完成 → 发 op40"那一步。

### 修复：第四种模式 `n30=delay`

`0x1c` 之后用 `threading.Timer` 延迟 N 毫秒再发 noti30，让客户端先跑完自己的场景初始化。

| 文件 | 改动 |
|---|---|
| `dnf/game.py` | 分支增加 `'delay'` 模式；新增 `_delayed_finish_loading()`（定时器线程内自吞异常并记日志） |
| `dnf/dungeon.py` | 新增配置项 `n30delay`（默认 1500，上限 10000，别名 `n30_delay`/`n30ms`） |
| `dungeon_mode.txt` | `n30=1c` → `n30=delay` + `n30delay=1500` |

默认行为不变：不加 `n30=delay` 时仍是原来的 `1c`/`both`/`297`。

### 实测结果：进图成功

```
13:53:57 MAP_STAGE op236 stage=0x001c
13:53:57 MAP_STAGE n30 delayed 1500ms          ← 先不发
13:53:59 FRAME opcode=40                       ← 客户端 1.5 秒后自己发了 op40
13:53:59 DUNGEON loaded map=3
13:53:59 SENT finish-loading-noti30-forced
13:53:59 MAP_STAGE n30 delayed send done
```

**客户端确实会发 op40**，只是要给它 1.5 秒。op40 到达时 `_handle_finish_loading(force=True)`
先赢，定时器那次发现已发过就自动退出——**不重复发 noti30**。

进图后客户端继续正常发包：`op321`、`op421`（心跳）、`op423`（加密容器）。

### 回归

`selftest.py` 仍 192 passed / 0 failed（自检用 `runs/dungeon_mode_*.txt` 独立配置，不受影响）。

### 教训

「客户端从不发 X」这种断言，必须先排除**是不是服务端没给它机会**。
这次把 0 次当成客户端能力缺失，直接导致把配置锁死在有副作用的选项上。
