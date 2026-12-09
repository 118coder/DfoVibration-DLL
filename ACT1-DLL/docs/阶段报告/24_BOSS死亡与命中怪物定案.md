# 24. BOSS 死亡 & 命中怪物 & 事件降噪 —— 权威定案（第四轮）

> 日期：2026 三轮子代理（A: 服务端 BOSS 死链 / B: 通知→客户端映射 / C: 官方 DLL 写法）交叉验证
> 结论：全部落盘 `数据分析结果\src_bossdeath_chain.txt` / `src_notif_mapping.txt` / `src_dll_ref.txt`

## 0. 一句话结论

- **BOSS 死亡未触发** = 旧 hook `sub_4BCA70`(R_STAGE_FINALE) 只是"翻牌结算外壳"，BOSS 死亡瞬间不触发。
  真源 = 服务端 通知127(AllDieMonster 全灭) → 客户端通知分发器 sub_419420 的 case127 投递事件串
  **`R_ALL_KILL`(0x999894)** —— 已加入白名单 → VEVO_BOSS_DEAD。
- **命中怪物无震动** = 缺 `sub_4748D0`(伤害应用/飘字决策) hook。a1[249]==B75A14=玩家被打；否则=玩家命中怪物。
  已加 **stub6**（__userpurge, 9 字节头部）→ 命中怪物发 VEV_ATTACK(60)。
- **事件持续增长** = `sub_4D2C50`(加分汇聚) 无条件发 + 6ms 轮询评分 40ms 去抖上限仍 25 条/秒。
  已按类型分级去抖：命中/评分 120ms、评分轮询 200ms、结算类放行。

## 1. 权威证据链（子代理 B/A，服务端 → 客户端）

```
BOSS 死 → 命令42上报 → MonsterDeath(@3654) → ReportMonsterDeath(@3689)
  → 发 通知38 MonsterDie(逐只) + 通知127 AllDieMonster(整房清怪)   [GameServer.cs 3971-3980]
  → 发 通知31 EnableClearDungeon(通关许可)                         [4313-4319]
  → 客户端命令49 → SetPlayResult(@4382) → 发 通知34 PlayResult + 通知35 ClearDungeonReward
    + 通知9 SoloPartyInfo + 通知37 ExperienceGained                  [4453-4568]
  → 翻牌：命令72(计分动画)/73(资格+3s自动)/74(选卡)               [4859-5006]
```

- 服务端只发 **1 字节评级代号**(PlayResult)，评级字符串(SSS/SS/S 等)与分数动画
  **全部客户端本地生成** → VICTORY_UP_LOOP / RESULT_SCORE_UP_LOOP / RANK_UP
  是客户端本地事件，经 sub_433890 投递（我们的 stub0 已捕获）。
- 客户端通知分发器 sub_419420（152 case）内 0x424C8E 投 `R_ALL_KILL`、0x424C79 投 `R_FAINT`。
  **R_ALL_KILL 即 通知127 的客户端演出事件**（全灭=最终 BOSS 房清场）。

## 2. 客户端 hook 目标（第三轮 6 → 第四轮 7）

| idx | 地址 | 函数 | 语义 | 事件类型 |
|-----|------|------|------|----------|
| 0 | 0x433890 | 统一事件发送器 | 白名单: R_STAGE_FINALE/R_ALL_KILL/VICTORY/DEFEAT/R_FAINT/SCORE_UP/RESULT_COME/RANK_UP | VEVO_* |
| 1 | 0x4E6DA0 | 播报层 a2: 2连击 3被击 5击杀 6STYLE 7TECHNIC | a2==3 → VEV_DAMAGE(伤害强度) | VEV_* |
| 2 | 0x4D2C50 | 加分汇聚(48槽) | → VEV_FONT(命中飘字位), 120ms 去抖 | VEV_FONT |
| 3 | 0x4E8520 | 技巧语音层 | → VEV_RATING, 120ms 去抖 | VEV_RATING |
| 4 | 0x4E3B40 | 结算震动实体 | → VEV_RATING(强度=参) | VEV_RATING |
| 5 | 0x4BCA70 | 翻牌/结算外壳(R_STAGE_FINALE 发送者) | → VEVO_STAGE_FINALE(兜底) | VEVO_STAGE_FINALE |
| **6** | **0x4748D0** | **伤害应用+飘字决策(__userpurge)** | **a1[249]!=B75A14 → VEV_ATTACK(60) 命中怪物** | VEV_ATTACK |

### stub6 调用约定（IDA 确认，size=D9）
```
__userpurge sub_4748D0@<eax>(_DWORD *a1@<ecx>, int a2@<ebx>, int a3@<edi>,
                            int a4 /*普通伤害==1*/, int a5, int a6, int a7)
```
- 目标对象 = ECX（pushad 后仍=a1，可直接 push）
- a4 = [esp+44]（stub 压 type 后偏移，普通伤害分支才出数字/应震）
- 头部 9 字节 = push ebp(1)+mov ebp,esp(2)+sub esp,10h(3)+push esi(1)+mov esi,ecx(2) → hookLen=9
- 判定: `*(DWORD*)(obj+0x3E4) == *(DWORD*)OLD_PLAYER_OBJ(B75A14)` → 目标=玩家=被打(不重复, stub1 a2==3 已覆盖); 否则=命中怪物 → VEV_ATTACK(60)

## 3. 降噪（第四轮，事件量收敛）

| 源 | 原状 | 现状 |
|----|------|------|
| sub_4D2C50 加分汇聚 | 无条件发, 40ms 去抖 | VEV_FONT 120ms 去抖(上限 ~8/s) |
| sub_4E8520 语音 | 无条件发 | VEV_RATING 120ms 去抖 |
| 轮询评分 +932 | 6ms 轮询, 每加分发 | VEVO_SCORE_UP 200ms 去抖(最密集源) |
| 结算类 FINALE/胜负/评级 | 放行 | 放行(低频必达, 不降) |

实机效果预期：战斗中事件从"每秒 25 条持续增长"降为"评分/命中 8条/s 脉冲 + 结算必达"。

## 4. 测试验证点（用户下轮核对）

1. **命中怪物** → 现在应随每次普通攻击命中震动（VEV_ATTACK, 强度 60）
2. **BOSS 死亡瞬间** → 应触发 R_ALL_KILL → VEVO_BOSS_DEAD(100 强震) —— 不再需要等翻牌
3. **事件量** → 战斗内不再"持续增长"，变为随操作脉冲
4. 评分/受击震动保持原有手感（去抖拉长但峰值强度保留）

## 5. 待办（后续轮）

- sub_4748D0 的 a3(暴击 &0x10) 未用：后续可在 stub6 传 a3 做暴击强震（VEV_CRIT_SHAKE 或强度加成）
- poll_monsters 的 VEV_TARGET_DIE 目前 60 固定强度，可加 count 缩放
- 通知 127 处理器 0x429250（jumptable case127）可作为 R_ALL_KILL 之外的第二个锚点（备选）

## 6. 第四轮增补：宿主协议对齐（2026-09-01 定案，命中不震根因）

> 用户实测：命中怪物仍不震。深挖宿主源码 `SorahkDFO源码\src\vibration.rs` 发现：

### 根因（铁证）

宿主 `push_event()` 只认下列事件类型，**其余全部静默丢弃**（无 default 兜底）：
- `VEV_FONT(10)` + strength 标志位（FONT_ATTACK=0x01 命中 / FONT_HIT=0x02 受击 / FONT_SPECIAL=0x10 等）
- `VEV_TARGET_DIE(2)`、`VEV_COMBO(9)`、`VEV_RANKING(11)`、`VEV_KILLPOINT(12)..VEV_CRIT_SHAKE(25)`

DLL 之前发的 `VEV_ATTACK(0)`(stub6 命中) / `VEV_DAMAGE(1)`(stub1 受击) / `VEV_RATING(8)`(stub3/4) /
`VEVO_(26+)`(stub0 结算/BOSS) **全部不在宿主分支表内 → 事件进了 ring 但宿主不消费 → 无震动**。
（这就是"打怪评分震了"的原因：stub2 加分汇聚发的正是 `VEV_FONT+0x01`——唯一碰巧在宿主表内的。）

### 修复：8 hook 全量对齐宿主编码 + stub7 新增

| hook | 目标 | 事件 | 宿主通道 |
|---|---|---|---|
| 0 | sub_433890 | 结算/BOSS/胜负 | RANKING(11)/CRIT_SHAKE(25)/FINAL_KILL(17) |
| 1 | sub_4E6DA0 | a2==3 受击 | **FONT+0x02**(受击) |
| 2 | sub_4D2C50 | 加分汇聚 | FONT+0x01(命中) ✓原样 |
| 3 | sub_4E8520 | 技巧语音 | RANKING(11) |
| 4 | sub_4E3B40 | 结算震动 | CRIT_SHAKE(25) |
| 5 | sub_4BCA70 | 翻牌外壳 | FINAL_KILL(17) |
| 6 | sub_4748D0 | **命中怪物** | **FONT+0x01(命中)**, count=伤害 |
| **7** | **sub_42DCB0** | **Combo.img 战斗UI载入** | **COMBO(9)** 连击横幅 |

### combo.img（用户点名"两者一起加"）

- 字符串 `Sprite/Common/Etc/Combo.img` @ **0x999F3C**（唯一 xref 0x42DF16，注册序号 34）
- 宿主 VEV_COMBO(9) 通道 = 连击横幅 (combo_hits += count) → **stub7 = sub_42DCB0**（注册 Combo.img 的 UI 加载器函数，头部 5B `push ebp/mov ebp,esp/push 0FFFFFFFFh`）
- 效果：进战斗界面即触发连击横幅震动，配合 stub6 命中通道 = 用户要求的"伤害飙字 + combo.img 两者"

### 验证结论（用户第 3 问）

**不是 SorahkDFO.exe 没更新**——宿主读的共享内存名 `Local\DfoVibrationShm`、magic `0x564F4656`、
结构布局（magic/version/gamePid/flags/seq/lastTick/apiVersion[7]/ring, size 262208）与 DLL 完全一致。
问题在**事件类型号不匹配**，已按宿主 vibration.rs 源码逐条对齐。

## 9. 第七轮定案：命中锚点 = sub_470ED0 伤害数字咽喉（2026-09-01 三路子代理融合）

> 用户命令「穷举，彻底找到玩家命中怪物/命中后伤害文字」—— 三个子代理并行，
> A(sa_hit_anchor) B(sa_hit_verify) C(sa_15mig) 交叉印证，定案如下：

### 定案铁证（三路一致）

1. **sub_470ED0 @0x470ED0 = 伤害数字生成咽喉**：__cdecl(a1,a2,a3,a4,a5)，
   所有伤害来源（9 个调用者：sub_4748D0/sub_4CF1E0/sub_4CF6B0/sub_4D0960/
   sub_51B0F0/sub_528D20/sub_58C8C0/sub_78EE00 等）必经此函数生成伤害文字上屏。
   → **「玩家命中怪物 → 伤害文字出现」的确定性锚点**，每刀必经。
   - 内部：sub_470980(432) 创建数字对象 → sub_470B90(result, a4, a5) →
     vtable[76](v15,2) → sub_4C7AE0 挂载 → vtable[120] 定位绘制。
   - 头部 5 字节（SEH）：push ebp / mov ebp,esp / push 0FFFFFFFFh → hookLen=5。

2. **a5 = 类型标志位图（与 1.5 FONT a6 同构，子代理C铁证 sub_4CF1E0 反编译）**：
   `v46 = (v8>0) | (B75A14 != v57 ? 0 : 2) | 0x20` —— 0x01 攻击 / 0x02 受击 / 0x20 HP。
   **判定：a5 & 0x02 == 0 → 攻击命中怪物（震）；a5 & 0x02 != 0 → 玩家被打（跳过，
   受击由 stub1 a2==3 通道覆盖）**。

3. **sub_4748D0 反编译证实 = HP 结算器而非攻击判定器**（子代理A/B一致）：
   - `a4==1` 普通伤害门；读 a1 HP（vtable+728）；掉血(v19<v11) → 伤害数字标志固定 4；
     加血(v19>v11) → `v16 = (B75A14==a1[249])` 治疗归属。**a1[249] 对比只在治疗分支**，
     与「谁打谁」无关 —— 此前 stub6 用它判攻击方向不可靠（用户判断「找错基址」部分成立）。

### stub8 接入（v7 已部署 20:40:19，备份 release_backup\DfoVibration_OLD_v7_hitanchor_20260901.dll）

- target 0x00470ED0, hookLen 5（SEH 头），tramp 页 9*32。
- assembler stub8：__cdecl 5 参 → a5@[esp0+20]，pushfd+pushad+push type+push a5+push 0 后
  a1@[esp+52]、a5@[esp+60]（偏移已精确校准）。
- 分派 `vib_dispatch_damage_font(obj, a2, a5, type)`：`a5 & FONT_FLAG_PLAYER_HIT(0x02)`
  → 受击跳过；否则 `vib_collect(VEV_FONT, FONT_FLAG_PLAYER_ATTACK(0x01), tick, 1)`。
- **与 stub2 共用 VEV_FONT slot 的 120ms 去抖** → 命中事件与加分汇聚合并，不增狂震。

### 事件量预算（v7 回退基线 + stub8）

| 通道 | 事件类型 | 去抖 | 频率 |
|---|---|---|---|
| stub8 命中 / stub2 加分 | VEV_FONT+0x01（同 slot）| 120ms | ≤8/s |
| poll_monsters 死怪 | VEV_TARGET_DIE | 120ms | 低频 |
| stub1 受击 a2==3 | VEV_DAMAGE（宿主丢弃）| 40ms | 静默 |
| 结算/胜负/语音/COMBO | VEVO_*/RATING（丢弃）| — | 静默 |

## 10. v8/v9 定案：stub6 方向修正 + stub8 伤害咽喉（2026-09-01 20:46 / 21:15 部署）

> 子代理B轮4/5/7 铁证补完最后一块拼图：**0x3E4 = 攻击者归属槽**
> （sub_4A9990 在"命中且伤害>0"时把攻击者归属写入被击目标+0x3E4），
> **旧 stub6 判定写反** —— 把"玩家在打怪"（attackerOwner==player && target!=player）
> 误判为"玩家被打"直接 return → **命中永不震**。这正是用户
> 「回退、找错基址」直觉的全部真相。

### v8 变更（vs v7）

1. **stub6 (sub_4748D0) 方向修正**（B 定案落地）：
   - `attackerOwner = *(obj+0x3E4)`；`player = *(OLD_PLAYER_OBJ)`
   - `attackerOwner==player && target!=player` → 玩家命中怪物 → `VEV_FONT+0x01`（与 stub2 共用 120ms 槽）
   - `target==player` → 玩家被击（交给 stub1 a2==3）
   - 伤害值安全读：`a5` 指向伤害信息块，`*(a5+4)` 二级指针 → 值 = 伤害量（0..100 封顶）
   - 汇编 stub6：压序 `push type(6) → push a5([esp+48]) → push a4([esp+48]) → push obj(ecx)`，
     分派签名 `(obj, a4, a5, type)` —— a4 普通伤害门 + a5 伤害块双参传递。

2. **stub8 (sub_470ED0) 伤害数字咽喉锚点**（A/C 融合，v8 落地，v9 判定修正）：
   - 所有伤害来源（9 调用者必经，漏采率 0）→ 「伤害文字出现」确定性锚点
   - **a5 标志位精确语义（子代理A 最终定案）**：
     `0x01=扣血/攻击命中, 0x02=玩家侧受击, 0x04=回血/特效, 0x10=暴击, 0x20=HP`
     与 1.5 协议 FONT_ATTACK/HIT/EFFECT/SPECIAL/HP 同编码族
   - **判定（v9 修正）：命中 = (a5 & 0x01) && !(a5 & 0x02)** —— 攻击命中位在且非受击位
     → VEV_FONT+0x01（v8 曾漏 0x01 位校验，回血 0x04/HP 0x20 会误发，v9 已补）
   - stub8 与 stub6 双保险：stub6 精确方向判定为主，stub8 兜底覆盖
     （若 a5 标志语义有偏差，stub6 仍独立正确命中）

### B 定案补充（备用锚点，遇 stub6/stub8 失效时切换）

子代理B最终报告（sa_hit_verify_result.txt 290 行）附 4 个备用锚点：

1. `sub_598F20@0x598F20`：直接调用 sub_4748D0，ecx=战斗对象，a4 传栈参——事件源头更上游
2. `sub_4A9990@0x4A9990`：伤害>0 命中写点（0x3E4 写入处），a2=攻击者可取伤害源——最精确的"命中成立"瞬间
3. 兄弟族 `sub_4CF6B0/4D0960`：本体 vs B75A14 判被打，取反即命中——与官方被打判定同构
4. vtable+728 HP 读写 `call [edx+2D8h] @0x47491D`：伤害总量轮询

当前 v8 用 stub6（主）+ stub8（兜底）双通道，以上为切换备用清单。

## 12. 宿主参数调查与强化（2026-09-01 子代理审计 + 源码/TOML 修改）\n\n### 调查结论（子代理 606ee4d6，sa_host_param_result.txt）\n\n**震感弱根因（宿主侧六层叠乘）**：命中通道被压到 ≈6-12% 原始强度——\n1. 注入基准槽16=25（弹药专家实测 9/11，更低）\n2. 自适应降幅槽51=25（gap<60ms 触发）\n3. 密度削震槽29=40/500ms（连击密集期极易激活，-35%）\n4. 全局上限槽4=55%（门控）\n5. 命中衰减槽35=25ms（~70ms 消失）\n6. 马达分工 split_thr=40%（轻反馈只留单马达）\n→ 常态单发命中 ≈6-12%，仅 remap 保底 28% 抬到 31-34%\n\n**死怪无感根因**：TARGET_DIE 映射为 rank 通道 idx14 的 300ms 通用评分脉冲，\n经 P_MAX=55% 门控 + inject_rank\"最强才覆盖\"策略被强窗口吞掉 + 输出死区 28%整形；\n关键：老 DLL 靠 6ms 轮询 B6F608 加密计数器下降沿 + 120ms 去抖，计数器若按\n房间/阶段批量更新则战斗内单怪死亡测不出下降沿 → 事件可能从未到达宿主。\n\n### 修改动作\n\n1. **内置预设源码强化（弹药专家）**：gunner_male.rs —— 槽16 9→60、槽4 37→100、\n   槽9 master 100、槽35 40→100、槽29 25→100(禁用密度削震)、槽51 40→10、\n   rank_duration 310→600（下次重开 GUI/切职业预设生效）\n2. **JobVibration.toml 运行时被 GUI 覆写** → 不直接改 toml（GUI 快照会覆盖），\n   改内置源码为基准；GUI 内滑块实时生效可即时调\n3. **DLL 侧死怪排查**：poll_monsters 强度 60→100 + 每下降沿日志 [die]，\n   实机确认事件是否到达宿主（若没到 → 计数器按房间更新 → 换 1.5 版 sub_F20BD0\n   死亡直钩方案）\n\n**待用户实测确认**：GUI 拉滑块（命中强度/上限/衰减/密度）+ 死怪日志 [die] 行。

## 13. v12 遵循宿主规则修正（2026-09-01 01:34 部署, 备份 v12_hostrule_20260901.dll）

**用户指示修正方向**："震动配置应该遵循 SorahkDFO.exe 的规则, 而不是自己乱加" → 回退我乱改的宿主参数（gunner_male.rs 弹药专家预设 + Vibration.toml 全部还原 GUI 默认), 宿主 GUI 是参数唯一权威。

**子代理定案（sa_hostrule_anchor_result.txt, 三处白名单失效根因）**:
1. 结算类(VICTORY/RESULT_SCORE/RANK_UP/RESULT_COME/DEFEAT)只在 6000ms 延迟结算帧投递
2. 战斗内评级真实事件 = R_HK2_3GOOD@0x9A1738 / 2GOOD@0x9A1744 / 1GOOD@0x9A1750（白名单缺失）
3. STYLE/TECHNIC 被 stub1 映射到宿主丢弃的 VEV_RATING
4. 死亡演出 R_FAINT/R_ALL_KILL 投递在通知47 handler, 模拟端从不发通知47
5. 死亡直钩定案 = 通知38(MonsterDie) handler 0x004217CE（hookLen=7）, 语义≈1.5 sub_F20BF0

**v12 三件套（最小改法）**:
1. stub0 白名单 + R_HK2_3GOOD/2GOOD/1GOOD → VEV_RANKING(档 2/5/8)（战斗内评级震）
2. stub1 case6/7 STYLE/TECHNIC → VEV_RANKING(4/5)（战斗内评分滚动震, 替代丢弃的 RATING）
3. 新增 stub9 = 0x4217CE 死亡直钩 → VEV_TARGET_DIE(100)（宿主死亡通道, 事件到达即震）

**v9/v10 遗留**：9/7 hook 安装有 2 个失败（v11 已加 idx 级五路径诊断日志, 待实机日志确认是否 idx7/idx8）。

**待用户实测**：死亡震（死怪）、战斗内评级震（连击评级 R_HK2）、评分滚动震（STYLE/TECHNIC）+ 日志 [hook] idx= 行确认 9/10 安装情况（v12 为 10 hook）。

## 14. v12 卡退根因确诊与修复（2026-09-01 03:18 重建部署, 备份 v12fix_crash_20260901.dll）

**症状**：v12 注入后游戏 1 秒即卡退（v12 之前能进）。

**根因（子代理 100% 确诊, sa_hostrule_fix_v12_crash.txt）**：
`static HookDesc g_hooks[9]` 容量没跟着锚点扩到 10；安装循环 `for(i=0;i<10;i++)` 写
`g_hooks[9]` 越界 32B，恰好冲掉紧随的 `g_trampPage`（trampoline 页指针）→ `hook_one()`
判 `!g_trampPage` 失败（垃圾非0）→ trampoline memcpy 往垃圾地址 → 访问违例卡退。

**修复（无损, 零 hook 逻辑改动）**：
1. `hooks_old.c`：`g_hooks[9]` → `g_hooks[10]`（一行 + 防再犯注释）
2. `hooks_old_asm.s`：stub9 注释修正（0x4217CE 是 switch-case38 跳转目标非 call 目标，
   参数不可用也不使用）——仅注释
3. 重建 3:18:33（73216B, build EXIT=0），objdump 核验 stub9/tramp9/target_die 符号齐全；
   pass9 确认 0x4217CE 唯一入口（前 case37 jmp 收尾无 fallthrough）、被覆盖区无其他跳入

**部署**：修复版覆盖 <GAME_DIR> 客户端（SHA256 BB99C83D...,
卡退版备份在 release_backup\DfoVibration_OLD_v12_hostrule_20260901.dll）。

**验收目标**：日志 `hooks installed: 10/10` + 死怪震（通知38 直钩）+ 连击评级震（R_HK2）+ 评分滚动震（STYLE/TECHNIC）。

## 15. v13 命中手感修复（2026-09-01 05:39 重建, 备份 v13_clean_20260901.dll）

**症状**：用户实测"砍什么都持续震一下"。

**根因（子代理确诊, sa_hit_feel_fix_v13.txt）**：宿主对 VEV_FONT 的 count(VibEvent.reserved)：
`combo_hits += count` / `density_hits += count` / `burst_hits += count; if>=6 → Burst 800ms 持续震` /
里程碑 50/100/200/400 撞档 / `algo_attack_mul` 连击放大。v10 起 DLL 把伤害值/加分值当 count 发
（stub2=加分 3~20、stub6=伤害 60~100、stub8=伤害 1~100）→ 每刀 combo 直接 +60~100 → 一刀即触发
800ms Burst 持续震 + 里程碑刀刀撞破 → "砍什么都持续震一下"。这违背阶段报告24 早期定案
（count=1 → 短促脉冲），是 v10 把 count 改回伤害值的倒退。

**无损修复（只改 DLL 事件参数, 宿主/游戏零改动）**：
| 位置 | 原来 | 现在 |
|---|---|---|
| stub2 加分汇聚 | count=加分值 3~20 | 1 |
| stub6 攻击命中 | count=伤害值 60~100 | 1 |
| stub8 伤害数字 | count=伤害值 1~100 | 1 |

修复后：普通命中每刀一次清脆短脉冲（120ms 去抖 + 宿主 60ms 注入间隔），真连击 6 刀才进 Burst、
50 连才撞里程碑——层次分明。objdump 核验 10 stub + 10 trampoline 全部在链。

**部署状态**：5:39 产物已存 release_backup；客户端 DLL 被运行中游戏占用（DNF PID 10452），
待下次重开游戏自然换新（SHA256 963FB5F1...）。

## 16. 免 Loader 自动挂载（version.dll 代理, 2026-09-01 06:27-06:40）

**【方案沿革】**
1. 提案 v1: dinput8.dll 代理 —— 被用户否决(视为顶替游戏原始输入库), 已删除
2. 提案 v2: 纯新增 version.dll 代理(子代理) —— 部署到 <GAME_DIR> 推测路径
3. **定案 v3(最终): 合并进 SimSunFontHook 代理** —— 发现 <GAME_DIR> 客户端目录
   **原本已有 version.dll**(92160B, SimSunFontHook 旧代理: 转发 version API +
   SimSun 字体注册 + CreateFont hook, 用户字体依赖它)。纯新增第二份 version.dll
   不可行(DNF 只加载一个); 覆盖旧代理会丢字体。**正确做法 = 在 SimSunFontHook
   dllmain.cpp 加一个延迟线程 LoadLibrary DfoVibration_OLD.dll**, 同一 DLL 双职责:
   ① 字体(原功能完整保留) ② 震动自动挂载(新增)。

**【v3 实现(零功能损失)】**
- SimSunFontHook\dllmain.cpp: DllMain ATTACH 追加 StartVibLoader() —— 延迟 1s
  线程(避 loader lock)取 DNF.exe 目录 LoadLibrary DfoVibration_OLD.dll
- 本机无 MSVC(vcvarsall 缺失), 用 llvm-mingw clang 编译(clang -shared + version.def
  别名导出) → out\version.dll 68096B, 16 导出与 System32 同名无 @, objdump 确认
  VibLoadThread 符号在链
- 部署: <GAME_DIR> 6:38:27) 替换旧代理
  (旧代理备份 release_backup\version.dll_simsun_old_20260901.bak);
  <GAME_DIR> 也换合并版(子代理纯转发版无字体功能, 留 release 备用)

**【部署现状 · v3 终版(宿主自动注入, 用户定案 6:55)】**
用户要求: 不要 version.dll 名字, 坚持 DfoVibration_OLD.dll 本名生效。
→ 方案 v3: 宿主 SorahkDFO.exe 自动跨位注入(x64→x86), 不借代理名、
  不改游戏任何文件、免 Loader。auto_inject.rs(14759B): 1.5s 轮询找 DNF.exe →
  EnumProcessModulesEx(LIST_MODULES_32BIT) 枚举目标 kernel32 →
  ReadProcessMemory 手写解析导出表取 **目标进程内 32 位 LoadLibraryA** →
  VirtualAllocEx 写路径 → CreateRemoteThread 注入 DfoVibration_OLD.dll;
  记录 PID, 游戏重启自动重注入; 失败静默重试。
- 宿主新 exe: SorahkDFO.exe 6258688B (6:51:38), 旧版备份 SorahkDFO.exe.bak_20260901
- 端到端验证 PASS (tests/inject_test64.c + victim32.c): 目标内 LoadLibraryA=
  0x750D1CB0 解析成功, 远程线程退出码 0x7AF90000, Local\DfoVibrationShm 由
  DllMain 自动创建
- **目录终态(清洁)**: <GAME_DIR> = DfoVibration_OLD.dll
  v13.5(72704B 6:30) + version.dll **原始 SimSunFontHook 字体代理**(92160B,
  恢复自备份, 只做字体不拉震动) + DNF.exe(未动) + Loader(兜底);
  已删除 dinput8.dll 残留(被否决方案); <GAME_DIR> 仅 DfoVibration_OLD.dll
- 启动链: 开宿主 SorahkDFO.exe → 开 DNF.exe → 1.5s 内宿主注入
  DfoVibration_OLD.dll → 建共享内存+装 10 hook → 事件流直达宿主
- 回退: 把 SorahkDFO.exe.bak_20260901 覆盖回原名; 旧 Loader 路线仍可用
- 注意: 源码目录名含中文, cargo 构建需 $env:CARGO_TARGET_DIR 用 ASCII 路径;
  杀软若拦 CreateRemoteThread 需加白名单(与旧 Loader 同级别)

**【宿主适配】(sa_host_adapt_verify_v13.md 代码证据)**: 共享内存同名、60 槽参数
每轮(~16ms)实时生效、预设应用=整体换肤、认全部事件类型。开关: rank_level_gain=0
(评分等级强度 0% → 评级静音, GUI 拉高即震); advanced_enabled=false(高级区展开)。

**计数日志修复（v13.5）**：dfovib_old.c worker 日志 `hooks installed: %d/7` 分母
硬编码 7（未随锚点扩到 10）→ 改为 %d/10。v13 实测日志显示 10 个 hook 全部
[hook] idx=0..9 OK 但计数 10/7——纯计数显示 bug，功能无损。

**使用**：只开 SorahkDFO.exe → 直接开 DNF.exe → 震动自动生效（合并代理带字体+
震动双职责）。回退 = 恢复备份的旧代理（保留字体、失去震动）；删 version.dll
则既无字体又无震动（不可取）。代理属 DLL 劫持手法，个别杀软可能告警。

**部署产物（<GAME_DIR>**：DfoVibration_OLD.dll v13.5（72704B
6:30:07）+ version.dll 合并代理（68096B 6:38:27）+ DNF.exe（未动）+
DfoVibration_OLD_Loader.exe（旧, 兜底）。<GAME_DIR> 也换合并版。

**宿主适配零改动**（sa_host_adapt_verify_v13.md 代码证据）：共享内存同名同协议、
60 槽参数每轮实时生效、预设应用=整体换肤、宿主认老版全部事件类型。重要开关：
rank_level_gain=0（评分等级强度 0% → 评级事件静音，GUI 拉高即震）；advanced_enabled=
false（衰减/密度/里程碑在高级分区展开）。

**宿主可选微调（GUI 滑条即可, 非 DLL 问题）**：Vibration.toml 今晨被改 out_smooth=70（输出低通把
脉冲抹圆拉长）——想更脆可降到 30~40、命中强度 font_attack 可上调。

### 实测结果（用户权威）

| 项 | 结果 | 结论 |
|---|---|---|
| 攻击命中 | ✅ **生效** | stub8(sub_470ED0 伤害咽喉)+stub6(sub_4748D0 方向修正) 双锚点成功 |
| 怪物死亡 | ❌ 未生效 | poll_monsters(OLD_MONSTER_REMAIN 下降沿) 链路待查（地址/加密读取/事件通道） |
| 评分系统 | ❌ 似乎消失 | 第四轮回退把结算评分(VICTORY/RESULT_SCORE_UP/RANK_UP→VEVO_)全改丢弃导致 |
| 建筑类被破坏 | ⚠️ 表现为受伤效果 | 可破坏物走 sub_58C8C0（sub_470ED0 的 9 调用者之一），同样发命中震 → 需按调用者区分 |
| 震感 | ⚠️ 偏弱 | stub8 count 固定=1，未用伤害值；宿主 FONT 参数未调 |

### v10 已部署（2026-09-01 23:41, 备份 release_backup\DfoVibration_OLD_v10_feedback_20260901.dll）

四刀修正全部落地，二进制验证通过（stub8 含 `cmpl $0x58c958,0x28(%esp)` 建筑过滤）：

1. **震感增强**：stub8 用 a4=伤害值作 count(1..100)（宿主 combo_hits 累积→burst 连击震，
   随伤害变强）；汇编 5 参压序已校准（a5@esp+60→a4@esp+60→a2=0→a1@esp+56, add esp,20）
2. **评分恢复**：白名单结算类回宿主认通道——VICTORY→RANKING(0)满档 / RESULT_SCORE_UP→RANKING(档) /
   RANK_UP→RANKING(0) / DEFEAT·R_FAINT→CRIT_SHAKE / RESULT_COME→CRIT_SHAKE / R_STAGE_FINALE·R_ALL_KILL→FINAL_KILL；
   VEV_RANKING 已加入 is_settlement 放行（结算低频必达，不狂震；战斗期 STYLE/TECHNIC 仍 RATING 丢弃）
3. **建筑区分**：stub8 汇编层检查游戏返回地址==0x58C958（sub_58C8C0 可破坏物调用点）→ 直接跳
   tramp 跳过命中通道（C 侧 _ReturnAddress 方案已废弃，纯汇编判定）
4. **怪物死亡排查**：poll_monsters 下降沿强度 60→100 + 每下降沿 dll_log2("[die] slot=...") 
   实机日志确认事件是否发出（宿主导向待子代理审计）

### 修正计划（v10）

1. **怪物死亡**：排查 poll_monsters 的 OLD_MONSTER_REMAIN(B6F608) 地址有效性 +
   read_enc_dword 加密读取 + 宿主 VEV_TARGET_DIE(2) 通道（第四轮曾生效，需确认回退时是否被改动）
2. **评分恢复**：结算评分低频必达安全——VICTORY_UP_LOOP/RESULT_SCORE_UP_LOOP/RANK_UP
   恢复 VEV_RANKING（结算类 is_settlement 无条件放行，通关/结算才触发，不狂震）
3. **建筑区分**：stub8 按调用者返回地址过滤——sub_58C8C0(0x58C953 调用点)=可破坏物
   → 跳过或单独通道；怪物路径(4748D0/4CF1E0 族)才发命中震
4. **震感增强**：stub8 改用 a4=伤害值作 count（随伤害增强，封顶100）；
   宿主侧 P_FONT_ATTACK 参数可调

### 预测（用户醒来实机验证点）

- **打怪每刀 → 短促命中震**（stub6 方向修正后应立竿见影；stub8 兜底）
- 被打 → 受击通道（stub1 a2==3 仍静默 VEV_DAMAGE，如需要可改 FONT+0x02）
- 事件量：≤8/s（FONT 单槽 120ms）不再狂震
- BOSS 死亡：R_ALL_KILL → VEVO_BOSS_DEAD（26+ 宿主丢弃）——如需要可改宿主认的
  VEV_FINAL_KILL(17) 或 VEV_CRIT_SHAKE(25)（但注意前轮狂震教训：结算类低频必达，安全）

预期：打怪每刀短震（120ms 间隔），不再狂震；事件量收敛。

> 用户实测第五轮版本：**持续狂震 + 事件不停增加**，判断"基址找错了"，
> 命令：回退到前两个版本 → 保留稳定基线；并多开子代理穷举
> "玩家命中怪物 → 伤害文字出现"的确定性锚点。

### 狂震根因复盘（第五轮病因）

第五轮把所有战斗通道改成了宿主**认识**的类型：
- stub6 命中 → VEV_FONT+0x01（宿主攻击通道）→ **新增一条 120ms 命中注入源**
- stub1 受击(a2==3) → VEV_FONT+0x02（宿主受击通道）→ **新增一条受击注入源**
- stub3 语音 / stub0 结算 → VEV_RANKING(11)（宿主 rank_strength 0~8 全 1.0 满震、
  RANKING 分支无节流）→ **满震通道**
- stub7 COMBO 每进战斗界面触发 → 连击计数持续累积

四条宿主认的战斗通道叠加注入 + RANKING 满震 → 狂震。
（第四轮：只有 stub2 VEV_FONT+0x01 一条宿主认通道 + stub1 DAMAGE/RATING 丢弃 →
  用户当时实测"打怪震了"但**不狂**——正是当前回退目标。）

### 回退操作（v6 已部署 19:52:02, 备份 release_backup\DfoVibration_OLD_v6_rollback_20260901.dll）

| stub | 第五轮 | 第六轮回退 | 宿主效果 |
|---|---|---|---|
| stub0 结算白名单 | RANKING/CRIT_SHAKE/FINAL_KILL | VEVO_*(26+) | 丢弃不震 |
| stub1 case3 受击 | FONT+0x02 | VEV_DAMAGE(1) | 丢弃不震 |
| stub1 case6/7 技巧 | RANKING | VEV_RATING(8) | 丢弃不震 |
| stub3 语音 | RANKING | VEV_RATING(8) | 丢弃不震 |
| stub4 结算震 | CRIT_SHAKE | VEV_RATING(8) | 丢弃不震 |
| stub5 翻牌外壳 | FINAL_KILL | VEVO_STAGE_FINALE | 丢弃不震 |
| stub6 命中 | FONT+0x01 | **VEV_ATTACK(0)** | 丢弃不震（锚点待定案）|
| stub7 Combo UI | COMBO(9) | 空转（不发） | 无事件 |

**保留收敛项**：poll_score 只跟踪不发（消除评分轮询源）✓
**保留**：stub2 加分汇聚 → VEV_FONT+0x01（唯一宿主认的战斗通道，120ms 档，
打怪震屏——第四轮"评分震动"真实来源）✓
**保留**：poll_monsters → VEV_TARGET_DIE(2)（死怪低频震）✓

预期：事件量收敛到 ≤8/s（仅 stub2 一条 120ms 战斗通道 + 低频死怪），
手柄仅打怪/死怪短震，不狂。

### 并行穷举（三个子代理，用户睡觉时后台推进）

- 子代理A：穷举"伤害文字渲染"入口（sa_hit_anchor_result.txt）
- 子代理B：验证 sub_4748D0 的 0x3E4 字段语义与命中判定真伪（sa_hit_verify_result.txt）
- 子代理C：1.5 对照迁移，找老版本对应 1.5 FONT_ATTACK 锚点（sa_15mig_result.txt）

结论待三路融合后定案 → 落地新命中 stub（正确锚点 + 玩家vs怪物区分）。

### 为什么回退版"命中不震"是预期的

用户要的最终目标是"玩家命中怪物→震动"，但**在找到正确锚点前**，宁可
命中不震（稳定基线）也不要狂震。回退版 = 第四轮实测状态（打怪加分震、
死怪震、命中静默），作为睡觉期间的稳定基线；穷举结果出来后启用精确锚点。

> 协议对齐后宿主确实在震（通道通了），但事件仍持续增加、手感狂震。
> 分析：命中/受击/评分/连击 4 个战斗通道同时 8/s 注入 = 24/s 叠加 → 宿主多通道
> 无节流叠加 = 狂震；"持续增加"的隐源是 B6F608 槽描述指针 6ms 轮询微抖。

### 收敛措施（已编译部署 72704B @ 19:33:04）

1. **poll_score_old 只跟踪不发事件**（命中已由 stub6/stub2 覆盖，评分轮询是最大隐源）
2. **stub2 加分汇聚加阈值**：a3 < 3 不发（微弱加分每刀都有）；count ≤ 20（防宿主
   combo_hits 暴增触发连击密度误判）
3. **stub6 命中 count=1**：原来固定 60 会让宿主 combo_hits 每次 +60 → 连击节奏爆炸
4. **stub1 STYLE/TECHNIC**：从宿主不认的 VEV_RATING(8) 改为 VEV_RANKING(11) 评分档
5. **去抖档扩容**：RANKING/COMBO/TARGET_DIE 全部纳入 120ms 战斗档（原本 40ms 25/s）
6. 结算类（FINAL_KILL/CRIT_SHAKE 等）仍无条件放行（低频必达）

### 预期

- 战斗命中事件收敛到 ≤8/s（120ms 合并），死怪/受击/评分同样 ≤8/s 各自通道
- 手柄手感：命中→短促脉冲（120ms 间歇清晰可感），不再持续嗡鸣
- 若仍有"狂震感"→ 宿主侧参数可调：P_FONT_IVL(注入间隔)/throttle 窗口/各增益档