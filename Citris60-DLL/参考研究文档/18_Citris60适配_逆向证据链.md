# 18 Citris60 适配 · 逆向证据链（静态阶段）

> 分析日期：2026-10-15（会话 1，静态全流程 + 构建）。分析样本 `exe备份\DNF.exe`（md5 `bee05eaa…`，= 游戏目录现网客户端，见 `17` 号 §0.2）。
> 分析库副本：`work\ida_citris\Citris60_copy.i64`（原库 `ida研究资料\DNF_Citris60.i64` 只读未动；该库用旧版 exe 3ff14cfd 建立，与现网 exe 仅差 7 字节调用重定向 @0x9EA69F-0x9EA6A6，四个锚点位置两版字节一致，已实测核对）。
> IDA 探针：`work\ida_citris\probeC60_1..11.py` + `out_C60_01..11.txt`（可复跑）；exe 裸扫脚本 `work\c60_*.py`。
> 置信度：【已证实】= 有反汇编直证；【推断】= 有间接证据；【未定位】= 剖面保持 UNRESOLVED。

---

## P0 加密四件套【已证实】—— 公式与 ACT1/ACT5 同构，仅全局不同

| 项 | ACT1 | ACT5 | **Citris60** | 证据 |
|---|---|---|---|---|
| 加密表 ctx 全局 | `0x00CFD458` | `0x01274818` | **`0x01298BC8`** | 解算器 sub_402180 内 `mov ecx, dword_1298BC8`；全库引用 11292 处（probe C60-10） |
| 运行时密钥全局 | `0x00CFD45C` | `0x0127481C` | **`0x01298BCC`** | 密钥初始化内 `mov [0x1298BCC], 0xA1B2C3D4` + `xor [0x1298BCC], esi` |
| 槽解算器 | sub_402030 | sub_402100 | **`sub_402180`** | out_C60_03 全量反汇编 |
| 表容量 | 0x200000 | 0x400000 | **0x400000** | 密钥初始化内 `push 0x400000` → ctor sub_BD49D0 |
| baseA / baseB | ctx+0x44/0x48 | 同 | **ctx+0x44 / ctx+0x48** | 解算器 `[ecx+44h]` / `[ecx+48h]` |

- **密钥初始化 = sub_BD4FD0**（0xBD4FD0..0xBD5040）：全库唯一 `0xA1B2C3D4` 立即数 @0xBD5011（probe C60-1 扫描）；`[0x1298BCC] = 0xA1B2C3D4 ^ ((rand()<<16)|rand())`（rand=0xC5D24C 调两次，shl 16 后 or）——与 ACT5 公式逐行同构。
- **解密公式（sub_402180 反编译）**：完整性 `(key ^ slot[0]) - slotAddr == slot[1]`（失败调 sub_BD46A0(slot,0x3F) 重算）；`idx = slot[1]`；`明文 = key ^ (baseA+4*idx) ^ *(baseA+4*idx)`，且与 baseB 表**交叉校验**（`cmp esi,edx`，失败调 sub_BD46A0(slot,0x40)）。
- **写路径变体**：sub_402320 / sub_404180（同式写双表），只读采集用不到。
- **结论**：`hooks_old.c` 的 `enc_key_old()/read_enc_dword()/enc_slot_ok()` 算法零改动，只换剖面两个全局。v0.1 无加密字段消费方（HP 槽未定位），常量被编译器消除属预期。

## P1 玩家对象 / 坐标【未定位】—— 实机标定路线

静态已做（probe C60-9/10/11）：

| 线索 | 结果 |
|---|---|
| CNUser vftable | `0x00D26ABC`（RTTI）；ctor = sub_4D85D0（无参）/ sub_4D86A0（1 参）；dtor = sub_4D75F0 |
| CNUser 构造/析构内的全局写 | 无（写点在别处，ACT5 的 sub_576EA0 式成对管理函数未找到） |
| 成对相邻全局存储扫描 | 794 对，头部全是 sub_44D6A0 的单例银行（0x108C6xx 区，管理器集合），非玩家对象 |
| case38 块内全局 | dword_10DCA48 / dword_10DC638（击杀计数单例）、dword_108C6F0——均非玩家 |
| sub_56D1F0（写 0x010DC134） | CNUser 的 UI 子对象清理，0x010DC134 是 UI 接口单例，非玩家 |

**实机标定法**（下一会话，沿用 ACT5 §六B 的运行时定位法）：
1. CE 扫坐标：城镇/副本走路时变化的 float 对 → 对象基址 → 回推全局（或 [pos] 探针 dump 候选对象字段）；
2. ACT5 经验：副本源与城镇源是**两个相邻全局**（0x10B2FDC/0x10B2FE0 成对），Citris60 大概率同构——找到副本源后查 ±4 邻位；
3. 坐标偏移 ACT1 +0x13C/0x140、ACT5 +0x16C/0x170，Citris60 介于两者之间（2009 构建），**必须实测**，不要猜。

## P2 hook 锚点（4/13 已装，v0.1）

| idx | 名称 | Citris60 | 入口 / hookLen | 证据 | 事件通道 |
|---|---|---|---|---|---|
| 8 | 伤害数字咽喉 | **`sub_4A5770`** | `55 8B EC 6A FF` / 5 | 见下 | FONT 0x01/02/04/08/10/20（stub13） |
| 1 | 播报层（评分） | **`sub_54BDA0`** | `55 8B EC 83 EC 0C` / 6 | 见下 | a2=6/7 → KILLPOINT「评分点」 |
| 9 | 通知38 怪物死亡 | **`0x0042C9DE`** | `8D 85 DC FD FF FF` / 6 | 见下 | TARGET_DIE（stub9） |
| 12 | 镜头震动汇聚点 | **`sub_548E20`** | `55 8B EC 8B 45 0C` / 6 | 见下 | VEV_KILL「释放技能」 |
| 0 | 统一事件发送器 | 【未定位】 | — | Citris60 无汇聚式发送器 | 结算类暂缺 |

### idx8 伤害咽喉 sub_4A5770【已证实】
- `CNRDNumberObject` vftable `0x00D23654`（RTTI 稳健链 COL→TD→类名，`work/c60_rtti_out.txt` 2074 个 vftable）。
- **ctor = sub_4A5350**（0x4A5350..0x4A56A4）：@0x4A5393 写 vftable；伤害钳位 ±0xF423F(999999)；按标志位选数字精灵：`al&1→0x8F`（命中）/ `&2→0x36`（受击）/ `&8→0x4A`（状态）/ `&4→0x2C`（回复，负值→0x40）/ `&0x10` 特殊（暴击）——**与 ACT5 ctor 完全同构，标志位语义一致**。
- sizeof(CNRDNumberObject) = **0x1E0(480)**，与 ACT5 相同（deleting dtor sub_4A5B30 内 `push 1E0h`）。
- **ctor 唯一调用者 = sub_4A5770**（0x4A5770..0x4A5B2C）：首调初始化 30 个对象池（dword_1091F40/54/5C/60/64），随后每次从池取对象 → `ctor(obj, a5, a6)`（@0x4A5AB5）。
- **14 个调用点**（probe C60-6）全部 `add esp, 18h` = **cdecl 6 参 `(Src,x,y,z,伤害=a5,标志=a6)`** —— 与 ACT5 布局一致 → **stub13**。
- 入口字节（现网 exe）：`55 8B EC 6A FF 68 67 A7 CA 00`，hookLen=5（55 8B EC 6A FF，指令边界验证通过）。

### idx1 播报层 sub_54BDA0【已证实】
- `__thiscall(this,a2,a3)`，`retn 8`；尾部 `cmp eax,7 → push "HK_TECHNIC"(0x00D3172C)`、`cmp eax,6 → push "HK_STYLE"(0x00D31718)`（probe C60-7 反汇编），**与 ACT1/ACT5 的 6=STYLE/7=TECHNIC 同码** → a2==6/7 发 KILLPOINT。
- 与镜头震动同被 `mov ecx,[reg+114h]` 模式调用（7 处，ACT5 的对应函数 sub_555D60 是 6 处）——调用方形态一致。
- 入口 `55 8B EC 83 EC 0C 8B 45`，hookLen=6。

### idx9 通知38 0x0042C9DE【已证实】
- 分发器 **sub_423620**（0x423620..0x42F857+尾块，巨型函数）：switch @0x42368A，**245 例跳转表 @0x00438438**（ACT5：262 例 @0x43DA08）。
- **case 38 → 0x0042C9DE**（probe C60-8 逐例读取）：`__RTDynamicCast(...,&IRDMonster)`（失败重试 `&IRDAICharacter`）→ 按数量循环调 `vtable+0x7EC`（=2028，**与 ACT5 同值**）→ 击杀计数（dword_10DCA48+0x60/+0x80 槽位累加）。
- 入口 `lea eax,[ebp-224h]` = `8D 85 DC FD FF FF`（hookLen=6，普通指令）；跳转表进入 → [esp] 非返回地址 → **stub9 全忽略参数**（与 ACT1/ACT5 同）。

### idx12 镜头震动 sub_548E20【已证实】
- `__thiscall(this,a2,a3)` `ret 8`：`[this+0xEC]=a2`、`[this+0xF0]=a3`；`a2==0` 清 `this+0x124/0x128`（停震）——与 ACT5 sub_552CF0 **逐指令同构**（字段偏移整体 -8：F4→EC、F8→F0、12C→124、130→128）。
- 定位法：调用方特征 `mov ecx,[reg+114h]` + push + call（ACT5 该模式 82 处命中已知的 0x552CF0 = 方法论交叉验证）；Citris60 唯一收敛点 = **sub_548E20，102 处调用**（0x5497D0 是读侧消费者）。
- 入口 `55 8B EC 8B 45 0C 53 8B`（与 ACT1/ACT5 签名逐字节相同），hookLen=6。

### idx0 统一事件发送器【未定位】——版本负结果
- Citris60 的结算状态串（VICTORY_UP_LOOP=0xEC0448 等）引用点在**状态机函数**里：sub_A9F0C0（thiscall，this+8/[esi+6C] 门控，VICTORY/DEFEAT/RANK_UP/RESULT_CHARACTER 四串汇入，但仅 1 个 xref=跳转表进入）、sub_A9EEF0（RESULT_COME，17 xrefs）、sub_AA18C0（RESULT_CHARACTER/RESULT_SCORE_UP_LOOP，巨型）。**无 ACT1/ACT5 式「775 调用者 cdecl(wchar_t*…) 汇聚发送器」**。
- 后续路线：钩 0xA9F499（VICTORY 串 push 点）附近需自写 stub 重放（`push offset` + 相邻指令），或接受结算类暂缺。v0.1 不装。

## RTTI 关键 vftable（`work/c60_rtti_out.txt`）

| 类 | Citris60 | ACT5 参考 |
|---|---|---|
| CNRDNumberObject | `0x00D23654`（构造点 0x4A5395/0x4A56D2） | 0x00D0F714 |
| CNUser | `0x00D26ABC`（0x4D7611/0x4D85F4/0x4D86C4） | 0x00D1189C |
| CNUserManager | `0x00D1CC90`（0x456EE0/0x456F93） | 0x00D0A2F8 |
| CNFrenzy | `0x00DEAB3C`（0x7A0D80/0x7A0E81） | 0x00DCE954 |

## 状态名（UTF-16LE，probe C60-1 双编码扫描）

| 名 | VA | 引用点 |
|---|---|---|
| R_STAGE_FINALE | 0x00D240B0 | 0x4adf18 / 0x4c3f51 / 0x5548de |
| VICTORY_UP_LOOP | 0x00EC0448 | 0xa9f499 |
| DEFEAT_DOWN_LOOP | 0x00EC0424 | 0xa9f4b9 |
| RESULT_COME | 0x00EC040C | 0xa9efd8 |
| RANK_UP | 0x00EC0468 | 0xa9f486 |
| RESULT_CHARACTER | 0x00EC0478 | 0xa9f300 / 0xaa1a0f / 0xaa1af9 / 0xaa1d9d |
| RESULT_SCORE_UP_LOOP | 0x00EC05B4 | 0xaa1b0c |
| COUNT_DOWN | 0x00EC04B0 | 0xaa04f2 |
| HK_STYLE / HK_TECHNIC | 0x00D31718 / 0x00D3172C | 0x54c25b+0x54d854 / 0x54c213 |
| HK1_FIGHT | 0x00EBA76C | 0xa478bc |
| R_ALL_KILL / R_FAINT | 0x00D1542C / 0x00D15444 | 0x42fb97 / 0x42fb90（Citris60 存在，ACT5 无） |

## 负结果（已排除，勿重复走）

1. **无汇聚式统一发送器**（见 idx0）——照搬 ACT5 的 sender 定位法会扑空。
2. **玩家全局不在成对存储扫描头部**——0x108C6xx 区全是 sub_44D6A0 的单例银行；0x010DC134/0x010DC138 是 UI 单例；dword_10DCA48/10DC638 是击杀计数单例。
3. CNUser 构造/析构函数体内**不写任何全局**（写点在管理器/外部）。
4. 镜头震动入口特征 `55 8B EC 8B 45 0C` 全库 640 处，单靠序言不可筛——必须用「调用方 `mov ecx,[reg+114h]` 收敛点」法（102 处唯一命中）。
5. IDA 字符串列表只有 4024 条（锚串全 MISS）——本客户端宽串未被 IDA 标记，**锚串必须用 exe 裸扫**（c60_scan1.py）。

## 构建与验证记录（v0.1，2026-10-15）

- 构建：`DLL源码\build_citris60.bat`（`-DVIB_TARGET=6`）→ `release\DfoVibration_Citris60.dll`，md5 `24cefed7425fc80f8d1c34ff8c7a369c`。
- 字节级验证【通过】：含四锚点地址 + 四组 8 字节签名 + `Citris60` 串 + `[hook] target=` / `UNRESOLVED` / `sig mismatch` / `hooks installed:` 日志串；**不含** ACT5/ACT1 任何锚点地址、无 "ACT5" 串。（加密常量/RTTI 常量/状态串因消费方未定位被优化消除，预期内。）
- 零回归【通过】：重建 ACT1 剖面（build_old.bat），ACT1 四关键地址全在、无 Citris60 泄漏、无 ACT5/Citris60 串。
- 入库：`release_backup\DfoVibration_Citris60_v0.1_静态四锚_20261015.dll`。
- 引擎改动：`hooks_old.c` 3 处 + `dfovib_old.c` 2 处 `#if VIB_TARGET == VIB_TARGET_ACT5` → `>= VIB_TARGET_ACT5`（命中分组计数 / HK1 播报 / 评分点分派 / 移动强度 100 / [pos] 探针）——ACT1 剖面编译路径不变。
