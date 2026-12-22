> **历史归档（2026-12-23 审计标注）**：本文为 2026-12-08 静态审计快照；2026-12-09（评分直传/槽位参数）与 2026-12-15（Camera.Event 默认 22、DIE 去门禁、ring 修订）后的差异已在表内标注更正。当前权威结论见 [技术文档_90CNX_全量_20261223.md](../技术文档_90CNX_全量_20261223.md)。

# 90JP → 90CNX 路径覆盖与差异矩阵

日期：2026-12-08　目标 EXE：`exe备份/DNF.exe`（112,930,816 B，ImageBase 0x00400000，PE timestamp 0x5C24898C）
方法：只读静态字节/反汇编（`work/jp_audit.py`、`work/audit_hooklen.py`），不依赖 IDA 库，未改 EXE。

## 结论先行

90JP 已识别的 13 条路径（11 探针 + 零 hook 轮询 + 解码/文本 + 机制）中，本版 **11 条有落点**（8 条功能性接线、3 条仅日志/登记），**2 条明确不适用或仅登记未接**。最关键补齐：FONT 六位单一主分类 + 6ms 冲刷、评分四跳安全门禁 + 10s 复检、赛季震屏 setter（→VEV_KILL）、BOSS 专用信号登记（不接）。

## 覆盖矩阵

| # | 90JP 路径 | 本版落点（地址/函数/事件） | 状态 | 证据（地址/字节/调用点） | 差异原因 |
|---|---|---|---|---|---|
| 1 | idx0 applyDamage `0x01C81B60` → 真死门禁 | 未定位独立等价；由 `vib_dispatch_die` 每次通知发 `VEV_TARGET_DIE(100)` 代偿（旧首次上报/玩家排除门禁已于 2026-12-15 移除） | **仅日志/代偿** | 全镜像 AOB `8B 86 D8 0C 00 00`（[esi+0xCD8] 读）**0 命中**；通知 0x26 handler `0x01FFF730` 序言 `55 8B EC 6A FF 68 20 5E 0F 04` | 结构重排，HP 写入点不同族；90JP 自己也在 v1.1.2 关掉 idx0 直达，仅保留登记 |
| 2 | idx1 unitDeath `0x01C8A9E0` → VEV_TARGET_DIE | `VX_DIE_MONSTER=0x01FFF730`（通知 0x26 handler，stub 2）→ VEV_TARGET_DIE(2) | **已接** | 通知注册模式命中；帧 `0x574`；序言 10B 签名门禁通过 | 用通知通道替代 JP 的对象虚表分发；2026-12-15 已移除玩家/首次上报门禁，每次通知发 TARGET_DIE(100) |
| 3 | idx2 setMaxHP `0x01C81BD0` | 无 | **不适用（发布版不装）** | 90JP `probejp.c:678 rel_keep[2]=0`，仅诊断安装 | 90JP 发布版本身不装，无需迁移 |
| 4 | idx3 unitCtor `0x02316D30` | 无 | **不适用（发布版不装）** | 同上 `rel_keep[3]=0` | 同上 |
| 5 | idx4 fontCreate `0x00D84500` → a6 六位分类 / 6ms 冲刷 | `VX_DAMAGE_FONT=0x01691C70`（stub 0）→ FONT_PRIO `{0x20,0x10,0x08,0x04,0x01,0x02}` 单一主分类 → `vib_flush_font()` 6ms → VEV_FONT(10) | **已接** | 字节 `55 8B EC 6A FF 68 5F C5 01 04`；唯一调用者 creator `0x01693F50`（29 调用点）在 `0x016940DF..0x01694100` 压 10 参，initializer arg5=`[ebp+0x18]`=creator arg6；函数内 `F6 45 18 01 / 02`、`A8 20`、`83 E0 14` 位测试实证 | 旧版按 `a6&0xFF` 逐条发（0x40 参与、多位重复）；已按 90JP v1.5.0/v1.2.1 修正 |
| 5b | 自身状态流 ret 过滤 `0x01E72AAD` | `g_vxSelfStateRet=0` / `g_vxSelfStateFilt=0`（维持关闭，**不可静态填值**） | **排除静态等价（钩点拓扑不兼容，留开关）** | 90JP 钩 **creator** `0x00D84500`，ret=游戏级调用方；本版 stub0 钩 **initializer** `0x01691C70`，`callsto` **1 命中** @`0x01694100`（creator 内）→ `g_vibFontRet` 恒为 `0x01694105`，无法区分任何流；creator 级同构链 AOB `8B 4E 6C 8D 44 03 0F 50 E8` **2 命中**（`0x028AD4A6`/`0x028AD513` → ret `0x028AD4C3`/`0x028AD530`），但 90JP 同 AOB **3 命中且仅 1 条**是自身状态 → 模式非唯一，且当前 hook 取不到该层 ret | 钩点层级不同使 JP ret 语义不可迁移；启用须先改钩到 creator（代码改动，本轮不做）；详见 `交接文档_90JP剩余项深挖.md` |
| 6 | idx5 shakeCore `0x01ECBEE0`（hookLen=11） | `VX_SHAKE_CONVERGE=0x02907630`（stub 1，按 Camera.Event 安装，默认 Event=22）→ `VEV_SHAKE_SCREEN(22)`，可选 21/25/0 | **已接（默认 Event=22）** | 字节 `55 8B EC 8A 45 24 56 8B F1 84 C0 75 16 38 86 B4 07 00 00` 与 JP 逐字节同构；capstone 审计 boundary=11 OK | 90JP v1.2.2 明确零发射，震屏走 KILL(21)；旧版常发 CRIT_SHAKE 属偏离 |
| 6b | idx6 shakeScreen `0x01ECD270` | `VX_SHAKE_SCREEN=0x02908D30`（stub 5，仅 diag）→ 仅计数 | **仅日志** | 字节 `55 8B EC 8B 45 2C 8B 55 28`；hookLen=6 capstone OK | 同上 |
| 7 | idx7 camSetter `0x01ECC100` | `VX_CAM_SETTER=0x029078C0`（stub 6，仅 diag）→ `[SHK]` 日志 | **仅日志** | 字节 `55 8B EC 51 8A 45 08 56 8B F1 3A 86 E1 07 00 00`；写 `[esi+0x7E1]`（JP 为 +0x7E5） | 90JP 发布版不装；词条标志偏移已变，先只记录 |
| 8 | idx8 seasonShake `0x01EC95E0` → VEV_KILL(21) | `VX_SEASON_SHAKE=0x02904F00`（stub 4）→ `amp*25` 截 100 → VEV_KILL(21) | **已接** | 调用点 `0x0142BA43`：`68 EE 02 00 00 6A 04`（push 750/push 4）→ `0x01FA2790` → `0x02524FB0` → `0x02904F00`；setter 写 `[esi+0x114]/+0x118/+0x11C`，序言 10B 与 JP 同款；capstone boundary=10 OK | 旧版完全缺失第三条震屏路径；已按用户既定决策接 KILL(21) |
| 9 | idx9 monsterDeath `0x01E0C570` → VEV_TARGET_DIE | `VX_DIE_MONSTER=0x01FFF730`（每次通知发 TARGET_DIE(100)；旧门禁已移除） | **已接** | `push 0x210E` 全镜像 0 命中；候选 `0x02A79D80`：`80 BE 58 02 00 00 00 C6 86 57 02 00 00 00 74`（[esi+0x258] 门禁 + 写 0x100）但无上报 opcode，未单独安装 | JP 的服务端上报函数在本版改走通知 0x26；避免野调用，合并到已验证通道 |
| 10 | idx10 bossKillShake `0x01ECC6A0` → VEV_FINAL_KILL(17) | 只登记：`VX_BOSS_SIGNAL_OBS=0x01CA7212`，6 个调用点 | **仅登记，未接** | `6A 1E 68 70 17 00 00`（push 30/push 6000）6 处：`0x01CA7212 / 0x02691F29 / 0x0269D993 / 0x0278F82C / 0x0280581D / 0x0312A5D1`；前置 `80 B8 84 07 00 00 00 75`（BOSS 门禁）；主目标 `0x02047360` getter → `0x02907E80` VM 跳板 | **用户明确"最终击杀不接（boss 死亡=怪物死亡）"**；且真实 setter 在 `.rebuild` VM 段二次跳转，不宜函数入口 hook。ini `FinalKill=1` 仅记日志，不装钩 |
| 11a | poll_rank_jp（评分对象 + KILLPOINT + RANKING） | `VX_SCORE_PTR=0x056A1B74`、`VX_FN_SCORE_DMG=0x028B35B0`、`VX_FN_RANK_LEVEL=0x028B0820`；安全门禁 + 10s 复检 + 等级直传 0..8 | **已接（加固）** | 0x056A1B74 镜像 20+ 处 `8B 0D 74 1B 6A 05`；rank_dmg `0x028B35C3 8B 10` → `0x028B35C7 8B 82 80 0C 00 00`（虚槽 0xC80）→ `0x028B35CD FF D0`；序言 `56 8B F1 E8 28 DB 0A 00 85 C0` | 旧版裸调无门禁、无复检、曾反序（2026-12-09 已修正为直传 0..8）；已按 90JP v1.8.2/v1.9.1 四跳 + TTL 缓存 + 10s 复检实现 |
| 11b | poll_move `0x042F32D0` +4/+8 | `VX_PLAYER_ACC=0x029610E0` + `VX_PL_XOFF=0xD0/YOFF=0xD4`，40ms 合并/300ms 停 | **已接** | `A1 B4 6F 7B 05 85 C0 75 05 A1 B0 6F 7B 05 C3`；采集器 6ms 节奏 | 用游戏自己的访问器代替裸全局，语义等价 |
| 11c | poll_player_hp（pl+0xCD8/+0x10B4，log-only） | `VX_PL_HP_OFF=0xCD8` 登记；本轮未新增发射 | **仅日志/登记** | `[esi+0xCD8]` 读在 90CNX 0 命中（95CN 有 4 处同字段访问，见 95CN 矩阵） | 本版结构族不同；不做无证据的字段读取 |
| 11d | poll_slots（槽4+5→ARMOR_BREAK；槽10+14→AERIAL 已停发） | `VX_FN_SLOT_SCORE=0x028B2140`；槽4+5→VEV_ARMOR_BREAK(19)；槽10+14 默认停发（`Aerial=1` 可恢复） | **部分已接** | 序言 `55 8B EC 8B 55 08 83 FA FF 0F 84`；`03 00 00` 越界 CRT 处理器已用 `s_slotConst<0x11` 显式门禁（2026-12-09 修正槽位/idx 取参） | 严格对齐 90JP v1.2.2：AERIAL 归因错误，留档不默认发 |
| 11e | vib_flush_font（6ms 冲刷） | `collector_thread` 改 `Sleep(6)` + `vib_flush_font()` | **已接** | 源码 `dfovib_90x.c:collector_thread` | 旧版 10ms 且无冲刷；已改 |
| 12 | dstr 解码钩 `0x02D6BE00` / TextOut（REFUSE 不发 COMBO） | **已定位 `VX_DSTR_UNWRAP=0x037DE240`**（24B 与 JP 逐字节相同；hookLen=6 完整指令边界；解密器 `0x037DE110`） | **已定位，默认不安装（只登记）** | 正确 AOB `55 8B EC 8B 45 08 66 8B 08 BA A1 2C 00 00 66 3B CA 75 05 83 C0 04 5D C3` **1 命中** @`0x037DE240`；`BA A1 2C 00 00` 2 命中，另一处 `0x06EFAE08` 后续字节分叉（`66 3B 65 02`）且 callsto=0，排除；`callsto 0x037DE240`=**121286**（超热，与 JP 59603 同级） | 上轮 `66 81 38 A1 2C` 0 命中是**搜错编码**（JP 真实为 `mov edx,0x2CA1`+`cmp cx,dx`）；按 90JP 发布版口径不装钩、不发 COMBO；见追加交接文档 |
| 13 | 机制：g_jp_diag / [PERF] / audit_hooklen / SHM v2 | `DfoVibrationVX.diag` 哨兵或 ini `Diag=1`；`[PERF]` 30s 汇总；`work/audit_hooklen.py` 7/7 OK；`VIB_SHM_VERSION=2` 未改 | **已接** | 见 `work/audit_hooklen.py` 输出 7/7 OK | 计数代替 hook 内写盘，避免游戏线程卡顿 |

## 剩余差异（需用户决策）

1. **BOSS 信号**：6 个调用点证据齐全（push30/push6000 + BOSS 门禁），但按用户决策未接 VEV_FINAL_KILL(17)。真实 setter 入口 `0x02907E80` 首字节 `E9 25 F1 0D 04` = 无条件 jmp 到 `0x069E6FAA`（`.tvm0` 段 0x068BB000..0x06ECB000），目标首字节 `68 DE 7D A2 99`（push imm32）为**变异 VM 字节码**，非原生函数序言；hook 风险高，维持只登记。
2. **自身状态流 retaddr**：静态可复现地**排除**——本版 stub0 钩 initializer 而非 creator，`g_vibFontRet` 恒为 `0x01694105`（initializer 唯一调用者），与 90JP 的 creator 级 ret 语义不同族；不填 `SelfStateRet`，维持开关 0；实机按 retaddr 聚合 Top-N 方案见追加交接文档。
3. **applyDamage / monsterDeath 独立函数**：本版结构域不同，未找到带 `push 0x210E` 上报 op 的死亡函数；已用通知 0x26 覆盖（旧 `[this+0x258]` 门禁已于 2026-12-15 移除），避免野调用。

## 本轮新增结论（90JP 剩余项深挖，2026-12-08）

- **dstr 解码钩**：从 `mov edx,0x2CA1`+`cmp cx,dx` 反查命中 `0x037DE240`，与 JP `0x02D6BE00` 24 字节逐字节相同；**登记但未安装**（超热函数，121286 调用点）。
- **自身状态流 retaddr**：静态排除静态等价；钩点层级差异是根因，需实机 Top-N 标定或改钩 creator（后者需用户授权）。
- 两版源码、DLL、EXE **本轮未改动**；所有结论来自只读静态审计。

## 可复跑命令

```bash
python "<WORKSPACE>/DfoVibration_90CNX/work/jp_audit.py" "<WORKSPACE>/DfoVibration_90CNX/exe备份/DNF.exe" verify
python "<WORKSPACE>/DfoVibration_90CNX/work/audit_hooklen.py" "<WORKSPACE>/DfoVibration_90CNX/exe备份/DNF.exe" 90CNX
python "<WORKSPACE>/DfoVibration_90CNX/work/jp_audit.py" "<WORKSPACE>/DfoVibration_90CNX/exe备份/DNF.exe" aob "6A 1E 68 70 17 00 00" 20
python "<WORKSPACE>/DfoVibration_90CNX/work/jp_audit.py" "<WORKSPACE>/DfoVibration_90CNX/exe备份/DNF.exe" aob "55 8B EC 8B 45 08 66 8B 08 BA A1 2C 00 00 66 3B CA 75 05 83 C0 04 5D C3" 10
python "<WORKSPACE>/DfoVibration_90CNX/work/jp_audit.py" "<WORKSPACE>/DfoVibration_90CNX/exe备份/DNF.exe" callsto 0x01691C70 20
```
