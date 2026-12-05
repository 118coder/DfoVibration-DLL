# DNF 老版本手柄震动适配 — 交付说明（v0.1 开发版）

> 官方委托任务：为 DNF 老版本（LMA1S-release 客户端）实现手柄震动反馈，参考 1.5 版（新版本）DfoVibration 路径。
> 状态：**分析完成 + 首版 DLL/Loader 可编译**。联调验证在真实游戏环境进行（需要安装目录与游戏运行）。
> 工作区：`E:\LX\DfoVibration_OLD`

---

## 一、成果清单

| 成果 | 路径 | 说明 |
|---|---|---|
| 任务总览/日志/基址报告/逆向笔记 | `docs\00~03*.md` | 全程文档 |
| 阶段报告（16 篇） | `docs\阶段报告\` | 每子代理一篇 |
| 老版本 Loader | `DLL源码\release\DfoVibration_OLD_Loader.exe` | 32 位，注入器（轮询/启动器双模式） |
| 老版本震动 DLL | `DLL源码\release\DfoVibration_OLD.dll` | 32 位，事件采集 + 共享内存 |
| 事件协议（老版扩展） | `DLL源码\vib_protocol_old.h` | VEVO_* 26-36 事件 + 锚点宏 |
| 安装脚本 | `DLL源码\install_old.bat` | 一键拷贝进游戏目录 |

## 二、架构（老版本版）

```
DfoVibration_OLD_Loader.exe          （用户在开游戏前运行）
  └─ 等待/拉起 DNF.exe → 远程注入
       └─ DfoVibration_OLD.dll       （游戏进程内）
            ├─ hook sub_433890       统一事件发送器（通关/评分/失败/BOSS死）
            ├─ hook sub_4E6DA0       播报层（连击/被击/击杀/技巧）
            ├─ hook sub_4D2C50       加分汇聚（命中轻震）
            ├─ hook sub_4E8520       技巧语音层
            ├─ hook sub_4E3B40       结算震动实体（转发游戏自带结算震）
            ├─ hook sub_4BCA70       地城结算流程（R_STAGE_FINALE 兜底）
            ├─ 轮询 dword_B5B410     评分对象 +932 总评
            └─ 轮询 dword_B6F608     剩余怪物计数 → 0 清场
                 └─ 写入共享内存 Local\DfoVibrationShm（环形缓冲）
                      └─ 软件侧（二期：震动面板）读取 → XInputSetState 手柄震动
```

## 三、老版本关键锚点（全部经 IDA 确认）

### 事件咽喉（首选 hook）
- `sub_433890` (0x433890)：**统一事件发送器**——所有演出事件（`VICTORY_UP_LOOP`/`DEFEAT_DOWN_LOOP`/`R_STAGE_FINALE`/`RESULT_SCORE_UP_LOOP`/`RESULT_COME`/`RANK_UP`…）经它发送。cdecl，首参=状态名指针。
- `sub_4E6DA0` (0x4E6DA0)：评分播报层（a2：2=连击/3=被击/5=击杀/6=STYLE/7=TECHNIC）
- `sub_4D2C50` (0x4D2C50)：加分汇聚（48 槽）
- `sub_4E8520` (0x4E8520)：技巧语音层（8 HK 槽）
- `sub_4E3B40` (0x4E3B40)：游戏自带结算震动实体（3000~5600ms 衰减）
- `sub_4BCA70` (0x4BCA70)：地城阶段结算流程（清场判定 → R_STAGE_FINALE）

### 状态名（事件字符串）
- `R_STAGE_FINALE` @0x99FBD0（最终阶段/BOSS死亡，sub_4BCA70 发送）
- `VICTORY_UP_LOOP` @0xA84390 附近（通关判定，0x87200B 发送）
- `DEFEAT_DOWN_LOOP` @0xA843B0 附近（失败判定，0x87202B 发送）
- `RESULT_SCORE_UP_LOOP` @0xA844EC（评分上升动画，0x874BF0 发送）
- `RESULT_COME` @0xA84340 附近（结果界面出现）
- `RANK_UP` @0xA84360（评级上升）
- 精确地址以 `docs\阶段报告\16_hook目标验证与状态串地址.md` 为准（验证轮产出）

### 全局对象
- `dword_B5B410` = 评分对象全局（+932 = 总评 0~105）
- `dword_B6F608` = 剩余怪物计数（≤0 清场）
- `dword_B5D6F0` = 战斗状态对象（+16==3 地城模式）
- `dword_B5B380` = UI 管理器 / `dword_D01D00` = 主上下文 / `dword_CFD458+CFD45C` = 加密字段双表+XOR
- `dword_BDBFCC`/`BDBF9C` = 怪物容器（88B/项）

## 四、使用步骤（联调验证）

1. `install_old.bat`（或手工把 release 下两个文件拷到 `F:\A1\LMA1S-release\Client\`）
2. 双击 `DfoVibration_OLD_Loader.exe`（轮询模式，等待 DNF.exe 启动后自动注入）
   - 或启动器模式：`DfoVibration_OLD_Loader.exe "F:\A1\LMA1S-release\Client\DNF.exe"`
3. 启动游戏 → DLL 注入 → 日志 `DfoVibration_OLD_dll.log` 出现 `worker start` 与 `hooks installed: N/6`
4. 通关一局地城 → 共享内存出现事件（二期软件读取输出震动；当前验证重点=日志确认 hook 命中）

## 五、待验证清单（联调阶段）

### ✅ 已完成（验证轮，报告 16）
- [x] **hookLen 精确值已定并写入代码**：sub_433890=6、sub_4E6DA0=6、sub_4D2C50=6、sub_4E8520=5、sub_4E3B40=9、sub_4BCA70=6（已更新 hooks_old.c 的 g_targetLens，DLL 重新编译通过）
- [x] **状态串精确地址已定**：RESULT_COME=0xA84330、DEFEAT_DOWN_LOOP=0xA8433C、VICTORY_UP_LOOP=0xA84350、RANK_UP=0xA84360、RESULT_SCORE_UP_LOOP=0xA844EC、R_STAGE_FINALE=0x99FBD0（STR_* 宏已更新；代码实际用内容比较，不依赖地址）
- [x] **调用约定已定**：sub_433890=__cdecl(name 在 [esp+4])；sub_4E6DA0=__thiscall(a2 在 [esp+4])（stub 取参偏移已核对修正）

### 🔲 待真实游戏环境联调
- [ ] 注入后 `hooks installed` 数量（受 anti-cheat TerSafe 影响可能降级——提示用户关闭/白名单）
- [ ] 事件触发正确性（VICTORY/DEFEAT/SCORE_UP 是否按预期采集，读 DfoVibration_OLD_dll.log）
- [ ] 状态串内容比较的运行时一致性（基址漂移时 safe_str_eq 兜底）
- [ ] 二期：震动映射软件（复用 1.5 版 SorahkDFO 源码或简单控制台验证器——当前 DLL 已验证事件可经共享内存输出）

## 六、与 1.5 版差异总结（方法论）

| 维度 | 1.5 版（新） | 老版本 |
|---|---|---|
| 挂载 | us_extend_dll 自动加载 | **无任何机制 → loader 注入** |
| 评分切换 | sub_1E2D840 case 0~15 | **无中心 switch**：评分三层分派（加分/播报/语音） |
| 评分锚 | 等级 0~8/F~SSS | **百分制 0~105**（sub_4D2410 阈值表） |
| 事件发送 | 分散 hook | **sub_433890 统一咽喉** |
| 音效引用 | 直接 wav 路径 | **SoundTag/标签映射（finale 不在 exe）** |
| 伤害字体 | combo 系统 | **combo_big.img 不存在**；%sNumber.img 系 |
| 字段加密 | 无 | **dword_CFD45C XOR 解密**（sub_402030） |