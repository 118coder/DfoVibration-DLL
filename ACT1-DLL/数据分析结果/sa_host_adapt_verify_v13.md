# 老版 DLL ↔ SorahkDFO.exe 宿主适配验证 + 参数调整指南 (v13)

> 结论先行: **适配已天然成立, 无需修改宿主或 DLL 代码。**
> SorahkDFO.exe 的震动参数(GUI 滑块 + 预设系统)对老版 DLL 发来的
> 事件流完全实时生效 —— DLL 只负责"采集事件", 强度/时长/间隔/
> 衰减/连击增强等全部由宿主参数决定。

---

## 1. 链路验证(代码证据)

| 环节 | 证据 | 结论 |
|---|---|---|
| 共享内存名 | 宿主 vibration.rs L1307 `OpenFileMappingW(w!("Local\\DfoVibrationShm"))` = 老版 DLL vib_protocol.h `VIB_SHM_NAME "Local\\DfoVibrationShm"` | ✅ 同名 |
| 协议版本 | 宿主 magic `VIB_SHM_MAGIC 0x564F4656` = 老版 DLL 同常量 | ✅ 一致 |
| 事件类型 | 宿主认 VEV_FONT(10)/VEV_TARGET_DIE(2)/VEV_RANKING(11)/VEV_KILL(21)/VEV_CRIT_SHAKE(25) 等 = 老版 DLL 发送的全部类型 | ✅ 全认识 |
| 参数加载 | 宿主主循环 L1284-1290 **每轮**从 `state.vibration_params[i]`(AtomicU32)读 60 槽 → `engine.tick()` L1008-1010 `self.p[i] = params[i]` | ✅ 实时 |
| GUI 写入 | 主窗口 L1315-1337「应用预设」把预设 `params[60]/item_lr[26]/rank_lr[30]/rank_type_gain[15]/rank_duration` 全量写入原子槽 | ✅ 预设即生效 |
| 滑块实时 | 各滑块直接写 `vibration_params`→ 引擎下一轮循环即用 | ✅ 免重启 |
| 持久化 | 「保存当前/应用预设」→ `save_vibration_to_file(Vibration.toml)` | ✅ 重启保留 |
| exe 与源码 | SorahkDFO.exe 8/16 14:19 构建 ≥ 源码 8/16 13:21 最新修改 | ✅ 无落后 |

---

## 2. 老版事件 ↔ 宿主 GUI 滑块映射表

| 老版事件(DLL 发) | 宿主处理分支 | 该用哪个滑块(GUI) | 配置文件字段 |
|---|---|---|---|
| 攻击命中 VEV_FONT+0x01 (stub6/8) | 飘字 a6=0x01 → `P_FONT_ATTACK` 槽16 | **「玩家命中反馈 (0x01)」** 主窗口 L1924 | `font_attack` |
| 受击 VEV_FONT+0x02 | a6=0x02 → `P_FONT_HIT` 槽17 | **「玩家受击反馈 (0x02)」** L1925 | `font_hit` |
| 评分大加分 VEV_FONT+0x01 (stub2) | 同上(命中通道) | 「玩家命中反馈」 | `font_attack` |
| 怪物死亡 VEV_TARGET_DIE (stub9) | `rank_gain[14]` 独立通道 | **「怪物死亡」** L2039 (评分细分区) | `rank_type_gain[14]` + `rank_duration` |
| 连击评级 VEV_RANKING (stub0) | 评分等级 → `rank_level_gain` | **「评分等级强度 %」** L1994 + **「评分时长」**(rank_duration) | `rank_level_gain` / `rank_duration` |
| 评分细分(击杀点/暴击等) | `rank_type_gain[idx]` | 评分细分区各滑块 | `rank_type_gain[...]` |
| 击杀 VEV_KILL (stub1 a2==5) | 释放技能通道? —— 宿主 VEV_KILL=21 走 rank 通道 idx? | (视映射) | — |
| 结算演出 VEV_FINAL_KILL/CRIT_SHAKE | rank_type 通道 13 | 评分细分区 | `rank_type_gain` |
| 注入间隔 | `P_FONT_IVL` 槽11 | **「飘字最小间隔 ms」** L1899 | `font_interval` |
| 命中衰减 | `P_DEC_ATTACK` 槽35 | 高级B区 **「普通命中衰减 ms」** L2585 | `advanced` 第16项 |
| 总强度 | `P_ATTACK` 槽0 / `P_MAX` 槽4 / `P_MASTER` 槽9 | **「攻击频率(总闸1)」L1742 / 强度上限 L1743 / 总增益** | `attack_gain`/`max_strength`/`master_gain` |
| 连击增强 | `P_BOOST` 槽6 | **「连击增强(渐进至上限)」L1745** | `hit_boost` |
| 输出平滑(拖尾感) | `out_smooth` | 「输出平滑 %」 L2282 | `out_smooth` |
| 输出重映射/死区 | `remap_min`/`out_threshold` | 「重映射最小输出 %」L2343 / 「输出低强度抑制 %」L2303 | `remap_min`/`out_threshold` |
| 马达分工 | `split_thr`/`split_enabled` | 「马达分工 (Xbox360)」L2361 | `split_enabled`/`split_thr` |

> 关键差异提醒: 宿主判定"命中"用的是事件 `reserved`(= 老版 DLL 的 count)。
> v13 已把 count 固定为 1, 宿主 combo_hits 每刀 +1 → 连击增强/里程碑/
> burst(≥6连)按真实连击节奏走, 预设里的 `hit_boost`/里程碑强度等参数
> 才"可感知"。**若 count 仍为伤害值, 预设的连击参数会被撑爆失真。**

---

## 3. 预设如何适配老版(DLL 不需要动)

宿主内置预设: 默认 / 高振幅 / 节奏律动 / 极简轻巧 / 实战竞技 / 测试版(全0),
外加职业预设(JobVibration.toml)。

- 预设 = 一组 `params[60] + item_lr[26] + rank_lr[30] + rank_type_gain[15]
  + rank_duration + rank_level_gain + out_smooth` 的完整快照;
- GUI「应用」按钮把快照全量写原子槽 → 引擎轮询时整体换肤;
- 老版事件流只看事件类型, 不区分版本 → 换预设后老版 DNF 的
  命中/死亡/评级手感整体变化; 无需重编译 DLL、无需重启游戏(宿主常驻)。

---

## 4. 操作顺序(建议)

1. 启动宿主 SorahkDFO.exe(1.5 版根目录, 读旁边 Config.toml/Vibration.toml);
2. 老版 DNF + Loader 正常注入老版 DLL(事件采集自动开始);
3. 宿主 GUI「震动」页: 预设下拉选一个 → 点「应用」→ 立即生效;
4. 精调: 命中强度 `font_attack`、飘字间隔、衰减、总闸、输出平滑;
5. 若想更细(衰减/密度/里程碑): 打开「展开高级参数分区」
   (advanced_enabled 开关, 当前配置为 false, 默认只调基础区);
6. 满意后点「保存当前」→ 写入 Vibration.toml, 下次启动保留。

---

## 5. 当前配置快照(9/1 6:00 宿主保存值)

| 字段 | 值 | 备注 |
|---|---|---|
| out_smooth | 55 | 输出平滑(比早先 70 已降, 更脆) |
| max_strength | 55 | 强度上限 |
| master_gain | 100 | 总增益满 |
| font_interval | 40 | 飘字最小间隔 40ms |
| font_attack | 25 | 命中强度 25 |
| font_hit | 30 | 受击强度 30 |
| hit_boost | 30 | 连击增强 30 |
| rank_type_gain[14] | 100 | 怪物死亡强度 100 |
| rank_level_gain | 0 | 评级等级强度 0(等级事件不震, 若要评级震调高) |
| rank_duration | 300 | 评分脉冲时长 300ms |
| advanced[16](槽35) | 25 | 普通命中衰减 25ms |

---

## 6. 已知注意点

- `rank_level_gain = 0` → 老版连击评级事件(VEV_RANKING)当前**不震**;
  若想评级也震, GUI「评分等级强度 %」调高即可(GUI 保存即生效)。
- 高级参数分区默认收起(`advanced_enabled=false`): 基础滑块够用,
  深度衰减/密度/里程碑需要展开高级区才能调。
- 宿主与 DLL 的共享内存只有**一份**: 宿主先启动或 DLL 先注入都行,
  宿主连接检测 `process_alive(s.game_pid)` 保证老版进程存活才读。
- 若出现"滑块调了没反应": 确认操作的是宿主 GUI 的震动页(不是 Config.toml
  的映射页), 且点在「应用」/滑块上; 引擎每 ~16ms 轮询, 无缓存延迟。

---

*本文档对应 sa_技术成果与原理总览_v13.md §4(精调指南), 两文档互为补充。*