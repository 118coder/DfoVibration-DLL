> **历史研究归档（2026-12-23 审计）：** 本文为早期阶段资料（大量地址/hook 结论属 90US 或旧版），不是 90CN 现行适配结论；文中 TextOutW、`n2500[5747]` 击杀计数、评分等级 2~8 等旧说法已被否证。
> **90CN 现行结论见 `技术文档_90CN_全量_20261223.md`。**

# DFO.exe 战斗系统逆向分析文档（USDOF 客户端）

> 本文档基于官方提供的 IDA Pro 9.4 分析库 `DFO.exe.i64` 批量反编译整理。
> 目的：为后续开发"攻击/命中/镜头 → 手柄震动"外置插件提供底层机制参考。
> 编制日期：2026-08-11

---

## 1. 程序总体架构

| 项目 | 内容 |
|---|---|
| 文件 | `DFO.exe`（87,171,072 字节） |
| 位宽 | **32 位 PE**（x86），ImageBase 0x00400000 |
| 入口 | 0x00401000（主代码段），文本段 0x00401000 – 0x05294000 |
| 函数总数 | 151,357（官方已命名 1,187 个） |
| 节区 | 节名被加密（`___`、`.naim`、`yagwkjhl` 等），非壳，代码可正常反编译 |
| 反作弊 | XignCode 残留 + 官方自研 `usdof_client_guard.dll`（仅模块固定+监控，不拦截扩展DLL） |

### 核心组件（导入表）
- **Lua 5.1.5**（lua_tinker 绑定）— 行为/AI/技能/UI 逻辑全在 Lua 层
- **Google protobuf** — 客户端/服务端协议（C2S/S1/S0 + 协议号）
- **Direct3D9 + D3DX9_43** — 渲染（无 D3D11）
- **DirectInput8**（`DirectInput8Create`）— 键盘/手柄输入（**游戏没有导入 XInput**）
- **FMOD** — 音频；**Awesomium** — UI 网页控件
- **ZeroMQ (libzmq)** — 本地进程间通信
- **steam_api**、wininet、ws2_32 — 平台/网络

### 版本特征
- Lua 标识串：`Lua 5.1.5 Copyright (C) 1994-2012 Lua.org`
- 开发者特征串：`puchikon@neople dungeon and fighter DNF...`（Neople 遗留）

---

## 2. 战斗系统 = Behavior（行为）系统

战斗逻辑的主干是 **Behavior 系统**：每个"行为对象"（怪物 AI、玩家技能体、被动对象）挂一张
Lua 状态机，C++ 层把事件分发给 Lua，Lua 通过 **AIBridge 查询接口** 反向读取对象信息。

### 2.1 行为事件分发表（关键挂钩点）

事件名表与回调指针表是两段连续数据，一一对应（名字表 +0x3F0 = 指针表）：

```
名字表 0x036BE014 ...         指针表 0x036BE404 ...
0x036BE014 "OnStartBattle"     0x036BE404 -> 0x00788870
0x036BE024 "OnResetComboDamage" 0x036BE45C -> 0x00788700
0x036BE038 "OnTargetUseSkill"   0x036BE458 -> 0x007886D0
0x036BE05C "OnChangeTargetHitable" 0x036BE450 -> 0x00788610
0x036BE074 "OnActionSkillEnd"   0x036BE448 -> 0x00788760
0x036BE088 "OnActionEnd"        0x036BE448 -> 0x00788760 (同一入口)
0x036BE094 "OnStartMap"         0x036BE444 -> 0x00788560
0x036BE0A0 "OnUseCubeSkill"     0x036BE440 -> 0x00788540
0x036BE0B0 "OnMyDie"            0x036BE434 -> 0x00788520
0x036BE0B8 "OnTargetDie"        0x036BE428 -> 0x007884C0
0x036BE0C4 "OnRevive"           0x036BE430 -> 0x00788520
0x036BE0D0 "OnAttackSuccess"    0x036BE438 -> 0x00788580
0x036BE0E0 "OnActiveStatus"     0x036BE42C -> 0x007884E0
0x036BE0F0 "OnChangeState"      0x036BE44C -> 0x007887F0
0x036BE100 "OnUseSkill"         0x036BE424 -> 0x00788460
0x036BE10C "OnActionAfterDamage" 0x036BE448 -> 0x00788760
0x036BE120 "OnDamage"           0x036BE420 -> 0x00788480  ★ 命中事件
0x036BE12C "OnAttack"           0x036BE43C -> 0x007885A0  ★ 攻击事件
0x036BE138 "OnMyState"          0x036BE43C 同表
0x036BE144 "AIEvent"            0x036BE400 表首
0x036BE3C4 "ProcDamage_Down"    0x036BE41C -> 0x00788750
0x036BE3D4 "Proc"               0x036BE418 -> 0x00788440
0x036BE3DC "Exit" / 0x036BE3E4 "Enter" / 0x036BE3EC "begin_pattern"
```

> 挂钩方式：进程内把指针表里的目标地址改为自己的中转函数（inline hook 或替换指针表项），
> 即可在攻击/命中/技能/战斗开始/连击重置的每个事件点上拿到精确时机。

### 2.2 事件回调反编译（Hex-Rays 输出节选）

```c
// 0x007885A0 OnAttack —— 攻击事件（每个攻击动作触发）
int __thiscall behavior_lua_vcall_OnAttack(_DWORD *this, int a2, int a3, int a4, int a5)
{
  if ( *(this + 436) != 0 )
    behavior_lua_call_zeroarg_wrapper(off_40F099C[0]);   // 回调 Lua
  return -1;
}

// 0x00788480 OnDamage —— 命中事件（a3 = 伤害对象指针）
int __thiscall behavior_lua_vcall_OnDamage(_DWORD *this, int a2, int a3, int a4, int a5)
{
  int v6;
  v6 = (*(int (__thiscall **)(int))(*(_DWORD *)a3 + 808))(a3);  // vtable[808] 取伤害值对象
  if ( v6 != 0 && *(_DWORD *)(v6 + 68) != 0 && *(this + 436) != 0 ) // 伤害值 != 0
    behavior_lua_call_zeroarg_wrapper(off_40F09A0[0]);
  return -1;
}
// 伤害对象 v6：*(v6+68) = 伤害数值（DWORD）。命中强度可直接读该值。

// 0x00788730 OnStartBattle —— 进入战斗
// 0x00788700 OnResetComboDamage —— 连击重置（a2 = 剩余伤害百分比）
// 0x00788760 OnActionEnd —— 动作结束/技能结束（a2 = 动作ID）
// 0x007884C0 OnTargetDie —— 目标死亡
```

### 2.3 Behavior Lua 事件名全集（0x036BE014 起）

```
OnStartBattle OnResetComboDamage OnTargetUseSkill OnWarningArea
OnChangeTargetHitable OnActionSkillEnd OnActionEnd OnStartMap
OnUseCubeSkill OnMyDie OnTargetDie OnRevive OnAttackSuccess
OnActiveStatus OnChangeState OnUseSkill OnActionAfterDamage
OnDamage OnAttack OnMyState AIEvent
ProcDamage_Down Proc Exit Enter begin_pattern
```

### 2.4 对象状态字段（Lua 上下文键名，0x036BE14C 起）

```
player / passiveObj / monster / character / ObjectType(枚举: friend/neutral/enemy)
ObjectGroup / hitable / stateTime / zVel / team / zPos / yPos / xPos
LookingLeft / level / state / objectID / enemyObjectIDList / targetObjectID
EnemyInfo / currentAIEventList / currentAction / nextAction / nextMoveMethod
downComboRemainDamagePercent / standComboRemainDamagePercent
aerialComboRemainDamagePercent / downComboRemainDamage / standComboRemainDamage
aerialComboRemainDamage
```

→ **连击伤害百分比**、**位置（xPos/yPos/zPos）**、**朝向（LookingLeft）** 都是现成的
震动调制信号。位置变化率 = 移动速度 = 镜头跟随速度。

### 2.5 镜头震动事件（★ 镜头表现数据源）

```
0x03CB25C8 "onShakeInput"  ← 唯一引用：sub_2AFADB0（0x02AFADC2 处）
```

`onShakeInput` 是**镜头震动输入事件**（受击震屏/技能震屏），处理函数在 `sub_2AFADB0`。
周边 Lua 事件：`onMoveCollisionX/Y/Z`、`onChangeLife`、`onCreateObject`、`onDestroyObject`、
`onRemoveAction`、`onStartTutorialDungeon`。

> 挂钩 `sub_2AFADB0` 即等于直接拿到"镜头在震"的精确时刻与强度上下文 —— 这是
> "镜头表现决定震动强度"需求的最直接输入。镜头缩放/移动本身在渲染模块（2.5D 卷轴），
> 可用玩家 xPos/yPos 变化率近似镜头运动量。

---

## 3. AIBridge —— 对象信息查询接口（Lua→C++）

### 3.1 注册表

`register_AIBridge` 注册了 Lua 全局查询函数（lua_tinker），实现集中在 `sub_2C57120` 等：

```
0x0377BE80 getAirComboHpRate   -> 0x00CBEF63  （空中连击掉血率）
0x0377BF4C getDamageValue      -> 0x00CBEE7D  ★ 伤害值
0x0377BF5C isEnableAttackAction -> 0x00CBEE6D ★ 是否处于可攻击动作
0x0377BFB8 getNumberOfAttackArea -> 0x00CBEE2A ★ 攻击判定区域数
0x0377BFF0 getObjectInfo       （见 AIBridge_getObjectInfo）
0x0377C000 AIBridge            （模块名）
其它：isActionEnd / isSkillUsable / isSkillCooltime / getBuffCount / isBuff /
      isBounce / isMovablePosX/Y / clearAction / getMyVisionRange / getMyWarlikeRange /
      isTargetActiveStatus / isMyActiveStatus / isEnableCustomAction / lookTarget /
      setActionMove / getMyVisionRange
```

### 3.2 对象信息投影（AIBridge_getObjectInfo_projection，0x00CBD830）

从对象指针读出一整份属性并写入 Lua table。虚函数表偏移（C++ 对象布局）：

| vtable 偏移 | 含义（由反编译推断） |
|---|---|
| +52 | 状态查询（参数 273=死亡？529/33=其它状态） |
| +60 | 状态位查询 |
| +68 | 对象类型/类别 |
| +84 | 对象数据 |
| +228 | 等级（level） |
| +316 | 存活标志（==0 → hitable） |
| +852 | 抗性/防御 |
| +904 | 朝向/方向 |
| +1016/1020 | HP（64 位）→ v85 = 100*min(HP,100)/HP 之类 |
| +1024 | 当前 HP |
| +1028 | 最大 HP → v84 = 100 * hp / maxhp |

```c
// 关键计算（0x00CBD830 内）：
v85 = 100 * v76 / v11;   // HP 百分比（v76=当前HP, v11=最大HP）
```

`AIBridge_getObjectInfo`（0x00CBE0B0）→ `sub_CBF580(dword_415C5D8)` 取行为管理器单例，
`dword_415C5D8` 是**全局根指针**（可作为外部内存方案的入口锚点）。

---

## 4. 官方外置 DLL 挂载协议（us_extend_dll）

已确认的官方扩展机制（先例：BGM-Restoration.dll、Audio-cleanup-v.dll）：

1. **位置**：`游戏目录\us_extend_dll\*.dll`
2. **协议**：32 位 DLL，导出 `XxxLoaded` 函数（如 `BgmRestorationLoaded`、
   `AudioCleanupVLoaded`、`UsdofSoundFixLoaded`），由**启动器（启动游戏.exe，内含
   "usdof_func_extend" 字符串）在 DFO.exe 启动时加载并调用**
3. **配置**：同目录同名 `.ini`（`[Main] Enabled=1 Interval=50 Debug=0` 风格，GBK/UTF-8 皆可）
4. **日志**：同目录同名 `.log`
5. **运行时**：模块只依赖 KERNEL32 + UCRT，无第三方依赖；官方守护
   （usdof_client_guard.dll）仅做模块固定，不拦截此渠道

> 因此震动插件的最稳妥形态：一个 `us_extend_dll\DfoVibration.dll`（导出
> `DfoVibrationLoaded`）+ 同目录 `DfoVibration.ini` + 配套 EXE 控制面板。
> 用户"开关"= EXE 勾选/INI 修改，无需改动游戏任何文件与键位。

---

## 5. 震动功能可行性映射

| 需求 | 数据源（本文档地址） | 方法 |
|---|---|---|
| 攻击频率 | OnAttack 0x007885A0 / 指针表 0x036BE43C | 事件计数 + 时间窗口滑动平均 |
| 命中效果 | OnDamage 0x00788480（伤害值 = 伤害对象+68） | 每次命中取伤害值 → 强度 |
| 命中强度增益 | OnTargetDie 0x007884C0、OnResetComboDamage 0x00788700 | 击杀/连击重置事件 |
| 镜头表现 | onShakeInput → sub_2AFADB0；玩家 xPos/yPos 变化率 | 镜头震动事件 + 移动速度 |
| 战斗开关 | OnStartBattle 0x00788730 / OnActionEnd 0x00788760 | 进场震 / 收尾震 / 空闲回零 |
| 手柄 | XInput（Xbox360 手柄标准 API） | DLL/EXE 内 XInputSetState 输出震动；XInputGetState 读输入做映射 |
| 不改键位 | 游戏输入走 DirectInput8，我们不触碰 | 手柄输入/映射全部在插件内部完成 |

## 6. 后续开发注意事项

- DLL 必须编译为 **x86 (Win32)**，运行库 /MD 或静态均可（先例 DLL 用 UCRT）
- 挂钩点地址固定（当前版本 DFO.exe 2026-07-23 build）；**每次游戏更新需用 IDA 重扫**，
  用"事件名字符串 → 引用 → 指针表"的流程可自动找回全部地址
- 共享内存/命名管道：与 EXE 控制面板通信用 `CreateFileMapping` + 事件+环形缓冲即可
- 游戏主线程即行为分发线程，挂钩回调必须**极短且非阻塞**（只写环形缓冲）
- 手柄枚举：XInput 最多 4 个设备；Xbox360 手柄无蓝牙（有线+无线接收器），
  Xbox One S/Series 手柄蓝牙模式同样走 XInput，API 一致

## 7. 关键地址速查表

| 地址 | 内容 |
|---|---|
| 0x036BE400 | Behavior 事件指针表（OnDamage 在 0x036BE420） |
| 0x036BE014 | Behavior 事件名表 |
| 0x00788480 / 0x007885A0 / 0x00788730 / 0x00788700 / 0x00788760 / 0x007884C0 | OnDamage / OnAttack / OnStartBattle / OnResetComboDamage / OnActionEnd / OnTargetDie 回调 |
| 0x00CBD830 / 0x00CBE0B0 | AIBridge 对象信息投影 / 查询入口 |
| 0x00CBEE2A-0x00CBEF63 | register_AIBridge 查询函数注册段 |
| 0x415C5D8 | 行为管理器单例全局指针 |
| 0x02AFADC2 (sub_2AFADB0) | onShakeInput 镜头震动事件处理 |
| 0x03CB25C8 | "onShakeInput" 字符串 |
| 0x03DC26B0 | "Lua 5.1.5" 版本串 |
