# 07 sub_42DCB0 UI 加载器解剖

> 任务：SA-UI1 — DNF 老版本（x86, LMA1S-release）sub_42DCB0 深度分析
> 数据来源：`E:\LX\DfoVibration_OLD\work\sa_ui1.i64`（master 独立拷贝）
> 原始数据：`E:\LX\DfoVibration_OLD\数据分析结果\sa_ui1_result.txt`（主结果）、`sa_ui1_helpers_result.txt`（被调函数）、`sa_ui1_final.txt`（常量验证）
> 结论分级：【已证实】= 反汇编/伪代码直接确认；【推断】= 证据链支持但未闭环；【待验证】= 需后续任务确认

---

## 一、结论先行（TL;DR）

1. **sub_42DCB0 不是"控件工厂"、不是 switch 表、不是字符串表遍历** —— 它是 **nengine::CNImagePackManager 的初始化/配置函数**（直线代码，410 条指令全无循环跳转，编译器完全展开）。
2. 结构分 4 段：① `operator new(0xB8)` + `sub_8E8450` 构造全局图像包管理器 → 存入 `dword_B5B380`；② **68 个 Sprite/interface 路径顺序注册**（thiscall `sub_8E7DD0`，模式 `mov ecx, dword_B5B380; push offset; call`）；③ `sub_8E7C00` 收尾；④ **28 组"按索引取图集 + 配置"**（`push 0; push N; call sub_8E7C70` → `mov ecx,eax` → `call sub_8E46D0(0)` 或 `call sub_8E3E20(2|3)`）。
3. **三个关键字符串的 xref 指令均为 `push offset; call sub_8E7DD0`（注册调用，thiscall，this=全局 dword_B5B380）**，位于注册序列的第 18 / 34 / 56 位（0-based 注册序），不存在独立分支：
   - `Sprite/Interface/NewResult/Result.img` @0x99A168 — xref `0x42DE16`（注册序 17）
   - `Sprite/Common/Etc/Combo.img` @0x999F3C — xref `0x42DF16`（注册序 33）
   - `Sprite/interface/battledungeon/battledungeon_result.img` @0x999BC4 — xref `0x42E076`（注册序 55）
4. **常量 N 即"UI 图集/界面注册索引"**【推断·高概率】：`sub_8E7C70(this, N)` 反编译为 `return *(this+8)[N]`（越界返回 0）—— 标准数组取下标。28 个 N ∈ [3,62] 全部落在 68 个注册序合法范围内，构成"**字符串 → 常量 N**"映射表（见第四节）。`battledungeon_result.img`（序 55）**只注册、未被配置**；`NewResult/Result.img`（序 17）与 `Combo.img`（序 33）在 C 段被配置（`sub_8E3E20(3)`，写对象 +37 字段=3）。
5. **调用者仅 1 个**：`0x40C4D3 → sub_40BE30`（游戏主程序初始化/主窗口创建流程，321 行，含 Win32 窗口与消息循环）。调用后立即用 `sub_8E7C70(dword_B5B380, 3)` 非空检查 + `sub_8E5AA0(91)` + `sub_8E7940(...)`（后两者疑似"取图集对象 → 绘制/挂接"）。

---

## 二、函数性质与完整伪代码（已证实）

```
[1] sub_42DCB0 基本信息
  函数范围: 0x42DCB0 - 0x42E3C1 (size 0x711), 段 nsn, 410 条指令
  伪代码 140 行（无 switch/循环，纯直线展开）
```

伪代码全貌（关键骨架，完整版见 sa_ui1_result.txt [2]）：

```c
int sub_42DCB0()
{
  v0 = operator new(0xB8u);                       // ① 构造管理器
  v1 = sub_8E8450(v0, dword_BF163C, 1u);          //   CNImagePackManager 构造(this+2=BF163C)
  dword_B5B380 = v1;                              //   存全局 this
  sub_8E7DD0(aSpriteInterfac);                    // ② 68 个路径注册
  sub_8E7DD0(aSpriteInterfac_0);
  ... (共 68 行, aSpriteInterfac_0.._63 + aSpriteCommonEt/_0/_1)
  sub_8E7C00(dword_B5B380, Block);                // ③ 收尾
  sub_8E7C70(4);  sub_8E46D0(0);                  // ④ 28 组: 取图集 + 配置
  sub_8E7C70(26); sub_8E46D0(0);
  sub_8E7C70(16); sub_8E46D0(0);
  sub_8E7C70(3);  sub_8E46D0(0);
  sub_8E7C70(32); sub_8E46D0(0);
  sub_8E7C70(5);  sub_8E46D0(0);                  // ── A 段(6 组): sub_8E46D0(0)
  sub_8E7C70(47); sub_8E3E20(2);
  sub_8E7C70(34); sub_8E3E20(2);                  // ── B 段(2 组): sub_8E3E20(2)
  sub_8E7C70(51); sub_8E3E20(3);
  ... (51,19,20,18,11,35,32,26,56,3,16,17,25,14,12,9,43,44,62,33)  // ── C 段(20 组): sub_8E3E20(3)
  return sub_8E3E20(3);                           // 尾调用形式
}
```

> 注：反汇编显示 ④ 的真实调用模式是 `mov ecx, ds:dword_B5B380; push 0; push N; call sub_8E7C70; mov ecx, eax; call sub_8E46D0/sub_8E3E20`。即 `sub_8E7C70` 有 2 个显式参数（固定 0 + 索引 N，hexrays 只显示其一），返回对象作为下一个调用的 this。

### 被调函数解剖（已证实，helper 结果）

| 函数 | 性质 | 伪代码关键 |
|---|---|---|
| `sub_8E8450` | CNImagePackManager 构造 (0xB8 对象) | `&nengine::CNImagePackManager::vftable`，this+8/this+9 清零 |
| `sub_8E7DD0` (69 引用) | **路径注册**（thiscall） | `new(0xB4)` → `sub_8E5C40(*(this+2))` 构造 CNImagePackEx → `std::string(a2)` → `sub_8E8890` |
| `sub_8E8890` | 向容器追加 28 字节元素（扩容逻辑） | `v10 = *(this+8); if 满: malloc+拷贝; else *(this+8)+=28`（STL vector 风格） |
| `sub_8E7C70` (499 引用) | **按索引取对象指针** | `if (a2 >= (*(this+9)-*(this+8))>>2) return 0; return *(this+8)+4*a2` |
| `sub_8E3E20` | 写对象字段 | `*(this+37) = a2`（+148 偏移，疑似渲染层/显示次序） |
| `sub_8E46D0` | 遍历对象子列表做处理（47 行）【待验证】 | `v6 = this[34]; result = *(this+32); do {...} while` |

> 【待验证】sub_8E7C70 索引的指针数组（this+8..this+9，4B 步长）与 sub_8E8890 的 28B 容器（this+4/8/12）是否同一对象上并存——数值上两套 begin/end 重叠，不排除 sub_8E8890 的 this 是子对象。索引与注册序的一致性见第四节论证。

---

## 三、68 个 Sprite/interface 字符串完整清单（已证实）

引用模式均为 `mov ecx, ds:dword_B5B380; push offset X; call sub_8E7DD0`。按注册序（0-based）：

| 注册序 | 字符串地址 | 路径（IDA 名） | push 指令 EA |
|---|---|---|---|
| 0 | 0x99A400 | Sprite/Interface/SelectCharacter.img (aSpriteInterfac) | 0x42DCF8 |
| 1 | 0x99A3D8 | Sprite/Interface/CreateCharacter.img (_0) | 0x42DD16 |
| 2 | 0x99A3B0 | Sprite/Interface/CharacterIllust.img (_1) | 0x42DD26 |
| 3 | 0x99A394 | Sprite/Interface/Base.img (_2) | 0x42DD36 |
| 4 | 0x99A368 | Sprite/Interface/ItemInventoryWindow.img (_3) | 0x42DD46 |
| 5 | 0x99A33C | Sprite/Interface/AvatarInventoryWindow.img (_4) | 0x42DD56 |
| 6 | 0x99A314 | Sprite/Interface/ItemTradeWindow.img (_5) | 0x42DD66 |
| 7 | 0x99A2E8 | Sprite/Interface/EquipmentShopWindow.img (_6) | 0x42DD76 |
| 8 | 0x99A2BC | Sprite/Interface/StackableShopWindow.img (_7) | 0x42DD86 |
| 9 | 0x99A294 | Sprite/Interface/DisjointShopWindow.img (_8) | 0x42DD96 |
| 10 | 0x99A270 | Sprite/Interface/QuestWindow.img (_9) | 0x42DDA6 |
| 11 | 0x99A244 | Sprite/Interface/QuestWindowEpicReward.img (_10) | 0x42DDB6 |
| 12 | 0x99A220 | Sprite/Interface/SkillBuyWindow.img (_11) | 0x42DDC6 |
| 13 | 0x99A1F4 | Sprite/Interface/SkillInventoryWindow.img (_12) | 0x42DDD6 |
| 14 | 0x99A1D0 | Sprite/Interface/StatusWindow.img (_13) | 0x42DDE6 |
| 15 | 0x99A1AC | Sprite/Interface/StatusIllust.img (_14) | 0x42DDF6 |
| 16 | 0x99A190 | Sprite/Interface/Popup.img (_15) | 0x42DE06 |
| **17** | **0x99A168** | **Sprite/Interface/NewResult/Result.img (_16)** | **0x42DE16** ★ |
| 18 | 0x99A148 | Sprite/Interface/CountDown.img (_17) | 0x42DE26 |
| 19 | 0x99A124 | Sprite/Interface/SelectDungeon.img (_18) | 0x42DE36 |
| 20 | 0x99A0F8 | Sprite/Interface/SelectDungeonWarning.img (_19) | 0x42DE46 |
| 21 | 0x99A0D4 | Sprite/Interface/QuestReward.img (_20) | 0x42DE56 |
| 22 | 0x99A0AC | Sprite/Interface/SelectDungeonHell.img (_21) | 0x42DE66 |
| 23 | 0x99A080 | Sprite/Interface/SelectDungeonHellFire.img (_22) | 0x42DE76 |
| 24 | 0x99A060 | Sprite/Interface/MiniMap.img (_23) | 0x42DE86 |
| 25 | 0x99A03C | Sprite/Interface/ClearReward.img (_24) | 0x42DE96 |
| 26 | 0x99A01C | Sprite/Interface/Chatting.img (_25) | 0x42DEA0 |
| 27 | 0x999FFC | Sprite/Interface/Compound.img (_26) | 0x42DEB6 |
| 28 | 0x999FE0 | Sprite/Interface/PVP.img (_27) | 0x42DEC6 |
| 29 | 0x999FBC | Sprite/Interface/PVPTimeCount.img (_28) | 0x42DED6 |
| 30 | 0x999F98 | Sprite/Interface/ClassChange.img (_29) | 0x42DEE6 |
| 31 | 0x999F78 | Sprite/Interface/Tutorial.img (_30) | 0x42DEF6 |
| 32 | 0x999F58 | Sprite/Interface/Community.img (_31) | 0x42DF06 |
| **33** | **0x999F3C** | **Sprite/Common/Etc/Combo.img (aSpriteCommonEt)** | **0x42DF16** ★ |
| 34 | 0x999F18 | Sprite/Common/Etc/CoolTimeEnd.img (aSpriteCommonEt_0) | 0x42DF26 |
| 35 | 0x999EF0 | Sprite/Interface/NewResult/Reward.img (_32) | 0x42DF36 |
| 36 | 0x999ED0 | Sprite/Interface/PVP_Result.img (_33) | 0x42DF46 |
| 37 | 0x999EA4 | Sprite/Interface/PVP_NormalizeEffect.img (_34) | 0x42DF56 |
| 38 | 0x999E80 | Sprite/Interface/PVP_RankSmall.img (_35) | 0x42DF66 |
| 39 | 0x999E58 | Sprite/Interface/PVP_RankSmallGlow.img (_36) | 0x42DF76 |
| 40 | 0x999E34 | Sprite/Common/Etc/CastingGage.img (aSpriteCommonEt_1) | 0x42DF86 |
| 41 | 0x999E14 | Sprite/Interface/ChampKeyFX.img (_37) | 0x42DF96 |
| 42 | 0x999DE8 | Sprite/Interface/CashShop/CashShopImg.img (_38) | 0x42DFA6 |
| 43 | 0x999DBC | Sprite/Interface/CashShop/CashShopBtn.img (_39) | 0x42DFB6 |
| 44 | 0x999D8C | Sprite/Interface/CashShop/CashShopBuyWindow.img (_40) | 0x42DFC6 |
| 45 | 0x999D5C | Sprite/Interface/CashShop/InformCashShop.img (_41) | 0x42DFD6 |
| 46 | 0x999D38 | Sprite/Interface/PVP_OnGameNet.img (_42) | 0x42DFE6 |
| 47 | 0x999D14 | Sprite/Interface/Channel_base.img (_43) | 0x42DFF6 |
| 48 | 0x999CEC | Sprite/Interface/Channel_monster.img (_44) | 0x42E006 |
| 49 | 0x999CD0 | Sprite/Interface/EPLP.img (_45) | 0x42E016 |
| 50 | 0x999CB0 | Sprite/Interface/Storage.img (_46) | 0x42E026 |
| 51 | 0x999C80 | Sprite/Interface/DungeonInfo/dungeoninfo.img (_47) | 0x42E036 |
| 52 | 0x999C4C | Sprite/interface/battledungeon/battledungeon.img (_48) | 0x42E046 |
| 53 | 0x999C24 | Sprite/interface/ItemProductWindow.img (_49) | 0x42E050 |
| 54 | 0x999BFC | Sprite/Interface/PrivateStoreWindow.img (_50) | 0x42E066 |
| **55** | **0x999BC4** | **Sprite/interface/battledungeon/battledungeon_result.img (_51)** | **0x42E076** ★ |
| 56 | 0x999BA4 | Sprite/interface/MailWindow.img (_52) | 0x42E086 |
| 57 | 0x999B84 | Sprite/interface/Awakening.img (_53) | 0x42E096 |
| 58 | 0x999B58 | Sprite/Interface/Coke_Vending_Machine.img (_54) | 0x42E0A6 |
| 59 | 0x999B2C | Sprite/Interface/Danjin_Gambling_Window.img (_55) | 0x42E0B6 |
| 60 | 0x999B08 | Sprite/interface/NPC_Dialog_UI.img (_56) | 0x42E0C6 |
| 61 | 0x999AE0 | Sprite/interface/NPC_Dialog_Face.img (_57) | 0x42E0D6 |
| 62 | 0x999AB0 | Sprite/interface/UserInfomation/userinfo.img (_58) | 0x42E0E6 |
| 63 | 0x999A90 | Sprite/interface/popup02.img (_59) | 0x42E0F6 |
| 64 | 0x999A70 | Sprite/interface/Storage2.img (_60) | 0x42E106 |
| 65 | 0x999A40 | Sprite/interface/Tutorial02/TutorialImage.img (_61) | 0x42E116 |
| 66 | 0x999A24 | Sprite/interface/global.img (_62) | 0x42E126 |
| 67 | 0x999A1C→0x999A24? 实为 0x999A10 附近…（精确地址 0x999FC，见原始数据）| Sprite/interface/npcsearcheffect.img (_63) | 0x42E136 |

> 地址订正：序 67 字符串地址以原始数据 sa_ui1_helpers_result.txt [H]#68 为准（push EA 0x42E136）。注意 IDA 命名序号（aSpriteInterfac_N）是 .rdata 数据顺序号，**≠ 注册序**（插入 3 个 aSpriteCommonEt 后错位 3）。
> ★ = 任务指定三个关键字符串。**三者均满足"注册序 = sub_8E7C70 常量列表中的对应索引"（见第四节）**。

---

## 四、字符串 → 常量 N 映射表（推断·高概率）

依据：`sub_8E7C70(this, 0, N)` = `*(this+8)[N]`（数组下标查表，已证实）；28 个 N 全部 ∈ [3..62] ⊂ [0..67]（68 个注册序合法域，已证实范围检查）；`sub_8E7C70` 与 68 个注册调用共享同一 this（dword_B5B380，已证实）。**推断 N 即注册图集索引**（图集被注册进 `dword_B5B380` 的 this+8 指针数组）。

| 段 | 后续调用 | 常量 N | 对应图集（注册序 = N） |
|---|---|---|---|
| A | `sub_8E46D0(0)` ×6 | 4 | ItemInventoryWindow.img |
| A | | 26 | Chatting.img |
| A | | 16 | Popup.img |
| A | | 3 | Base.img |
| A | | 32 | Community.img |
| A | | 5 | AvatarInventoryWindow.img |
| B | `sub_8E3E20(2)` ×2 | 47 | Channel_base.img |
| B | | 34 | CoolTimeEnd.img |
| C | `sub_8E3E20(3)` ×20 | 51 | DungeonInfo/dungeoninfo.img |
| C | | 19 | SelectDungeon.img |
| C | | 20 | SelectDungeonWarning.img |
| C | | 18 | CountDown.img |
| C | | 11 | QuestWindowEpicReward.img |
| C | | 35 | NewResult/Reward.img |
| C | | 32 | Community.img（重复配置） |
| C | | 26 | Chatting.img（重复配置） |
| C | | 56 | MailWindow.img |
| C | | 3 | Base.img（重复配置） |
| C | | 16 | Popup.img（重复配置） |
| C | | **17** | **NewResult/Result.img** ★ |
| C | | 25 | ClearReward.img |
| C | | 14 | StatusWindow.img |
| C | | 12 | SkillBuyWindow.img |
| C | | 9 | DisjointShopWindow.img |
| C | | 43 | CashShop/CashShopBtn.img |
| C | | 44 | CashShop/CashShopBuyWindow.img |
| C | | 62 | UserInfomation/userinfo.img |
| C | | **33** | **Combo.img** ★ |

**要点**：
- NewResult/Result.img（17）和 Combo.img（33）在 **C 段** 被配置（写对象 +37 字段 = **3**）；battledungeon_result.img（55）**只注册不配置**（默认字段）。
- 三段常量语义【待验证】：`sub_8E3E20(k)` 写 `*(obj+37*4)=k`（k=2/3，疑似"界面显示次序/渲染层"）；`sub_8E46D0(0)` 遍历对象 this[34] 子列表，语义未定。

---

## 五、三个关键 xref 调用上下文（已证实，反汇编摘录）

### 5.1 `Sprite/interface/battledungeon/battledungeon_result.img` @0x999BC4（xref 0x42E076；注册序 55）
```asm
0x42E066: push offset aSpriteInterfac_50  ; "Sprite/Interface/PrivateStoreWindow.img"(序54)
0x42E06B: call    sub_8E7DD0
0x42E070: mov     ecx, ds:dword_B5B380
0x42E076: push    offset aSpriteInterfac_51  ; "Sprite/interface/battledungeon/battledungeon_result.img"(序55) ★
0x42E07B: call    sub_8E7DD0                ; 注册
0x42E080: mov     ecx, ds:dword_B5B380
0x42E086: push    offset aSpriteInterfac_52  ; "Sprite/interface/MailWindow.img"(序56)
0x42E08B: call    sub_8E7DD0
```
上下文：夹在 PrivateStoreWindow（序54）与 MailWindow（序56）之间的**纯注册**，无分支、无配置。

### 5.2 `Sprite/Common/Etc/Combo.img` @0x999F3C（xref 0x42DF16；注册序 33）
```asm
0x42DF06: push offset aSpriteInterfac_31  ; "Sprite/Interface/Community.img"(序32)
0x42DF0B: call    sub_8E7DD0
0x42DF10: mov     ecx, ds:dword_B5B380
0x42DF16: push    offset aSpriteCommonEt     ; "Sprite/Common/Etc/Combo.img"(序33) ★
0x42DF1B: call    sub_8E7DD0
0x42DF20: mov     ecx, ds:dword_B5B380
0x42DF26: push    offset aSpriteCommonEt_0   ; "Sprite/Common/Etc/CoolTimeEnd.img"(序34)
0x42DF2B: call    sub_8E7DD0
```
上下文：Interface 段结束 → Common/Etc 段开始的第一项，后接 CoolTimeEnd / NewResult/Reward / CastingGage 等。

### 5.3 `Sprite/Interface/NewResult/Result.img` @0x99A168（xref 0x42DE16；注册序 17）
```asm
0x42DE06: push offset aSpriteInterfac_15  ; "Sprite/Interface/Popup.img"(序16)
0x42DE0B: call    sub_8E7DD0
0x42DE10: mov     ecx, ds:dword_B5B380
0x42DE16: push    offset aSpriteInterfac_16  ; "Sprite/Interface/NewResult/Result.img"(序17) ★
0x42DE1B: call    sub_8E7DD0
0x42DE20: mov     ecx, ds:dword_B5B380
0x42DE26: push    offset aSpriteInterfac_17  ; "Sprite/Interface/CountDown.img"(序18)
0x42DE2B: call    sub_8E7DD0
```
上下文：Popup（序16）与 CountDown（序18）之间。三者全部 xref 唯一（`XrefsTo` 各 1 个，均为该 push 指令）。

---

## 六、调用者列表（已证实）

`XrefsTo(0x42DCB0)` 仅 1 项：

| 调用点 | 调用者函数 | 性质 |
|---|---|---|
| 0x40C4D3 | `sub_40BE30` (0x40BE30-0x40C6F0, 321 行) | 游戏主程序初始化（this=esi；含 Win32 窗口创建、消息循环、`PostQuitMessage`、大量配置调用） |

调用点上下文（0x40C4D1-0x40C4EB）：
```asm
0x40C4D1: mov     ecx, esi
0x40C4D3: call    sub_42DCB0                ; ※ 唯一调用：UI 图集系统初始化
0x40C4D8: mov     ecx, ds:dword_B5B380      ;   this
0x40C4DE: call    VirtualProcessor::GetLocation(...)
0x40C4EB: push    3
```
调用后（伪代码 [6]）：
```c
sub_42DCB0();
sub_8E7C70(dword_B5B380, 3u) != 0            // 取图集 3 (Base.img) 做非空检查
sub_8E5AA0(91)                               // 91 索引查表(另一张表)【待验证】
sub_8E7940(&v52)                             // 用图集对象执行绘制/挂接【待验证】
```
即：**"战斗地牢结算界面"不是由 sub_42DCB0 的某个分支专门加载的** —— 它只是图集注册表的第 55 项；实际装入/显示结算界面由后续的 `sub_8E5AA0` / `sub_8E7940` 及更高层 UI 逻辑（sub_4A2900 等，见 01 任务日志中的其它锚点）负责。

---

## 七、【待验证】与下一步建议

1. **【待验证】** sub_8E7C70 的 this+8 指针数组是否与 68 个注册图集严格顺序一致 —— 建议 decompile `sub_8E5C40`/`sub_8E8890` 的反汇编，确认 this 链与数组填充点（sub_8E8890 的 this+8 写入是否就是 sub_8E7C70 读的那个 this+8）。
2. **【待验证】** `sub_8E46D0`（A 段 6 个图集）的语义：遍历 this[34] 子列表，建议继续解 47 行伪代码 + 其 7 个调用者。
3. **【待验证】** `sub_8E3E20` 写 `*(obj+37*4)=k`（k=2/3）的字段语义 —— 建议对照 CNImagePackEx 布局（sub_8E5C40 构造的 0xB4 对象）与后续使用者。
4. **【下一步建议】** 顺藤：`sub_8E5AA0`（91 常量、疑似第二张 UI 表）与 `sub_8E7940`（图集使用入口）→ 再追 `sub_4A2900`（battledungeon_result.img 的第二个注册点 0x99EDAC）→ 可定位"战斗地牢结算界面"的真正创建/显示路径。
5. 用户提到的第二锚点 `0x99EDAC→sub_4A2900@0x4A296A`（Interface/BattleDungeon/battledungeon_result.img 的另一个副本）**不在** sub_42DCB0 内，属于另一条加载路径，建议作为 SA-UI2 任务。