# 90JP hook 稳定版 v3.0.2 说明（2026-12-23）

> 对应源码：`90JP-DLL/DLL源码_90JP_hook_stable/`  
> 产物版本串：`DfoVibrationJP v3.0.2-hook-stable`  
> 目标客户端：90JP `ARAD.exe`（ImageBase `0x00400000`，已知 91,209,728 / 91,197,440 B 两个样本）  
> 共享内存协议：`Local\DfoVibrationShm`（与 90US / 旧 90JP 完全一致，宿主零改动）

## 1. 为什么从纯轮询切回 hook

纯轮询 v2.0.1 解决了“改代码页/装探针可能影响游戏”的稳定性顾虑，但实测发现它的命中通道只是**近似**：

- 它把评分对象 `score+0xC0C` 的正增量当成“命中”，但该字段是评分点累加器、读后清零，在某些对局/副本里整局为 0；
- 诊断日志实测：副本内连续击杀怪物，`hit=0 hurt=0 die=0 kp=0`，只剩 `move` 事件；
- 玩家 HP 两对候选偏移读出的值也不像正常血量（`A=008872C8:...`、`B=0`）。

hook 版直接从游戏调用参数取事件，命中/受击/死亡不依赖这些内存字段，因此作为主线恢复；同时保留纯轮询源码作为只读参考/降级方案。

## 2. 当前默认装哪些 hook

源码保留旧版全部 7 个锚点（地址、序言签名、hookLen、汇编 stub 都在），通过 `g_keep` 控制默认安装：

| 索引 | 名称 | 地址 | hookLen | 默认 | 用途 |
|---|---|---|---|---|---|
| 0 | `fontCreate` | `0x00D84500` | 10 | 开 | FONT 6 位：命中/受击/DOT/特效/状态等 |
| 1 | `monsterDeath` | `0x01E0C570` | 10 | 开 | `VEV_TARGET_DIE`（BOSS 也是怪物，死亡走这里） |
| 2 | `bossKillShake` | `0x01ECC6A0` | 12 | 关 | 锚点保留；语义是 3 参 setter，不是击杀事件，默认不发 `FINAL_KILL` |
| 3 | `seasonShakeBody` | `0x01EC95F4` | 6 | 开 | `VEV_KILL`（赛季/技能震屏） |
| 4 | `shakeCore` | `0x01ECBEE0` | 11 | 关 | 10 参函数，旧实现只读 2 参；启用前需修参数解析 |
| 5 | `shakeScreen` | `0x01ECD270` | 6 | 关 | `shakeCore` 的纯转发器，启用会重复计数 |
| 6 | `camSetter` | `0x01ECC100` | 10 | 关 | 诊断锚点，发布版零发射 |

`g_keep = {1, 1, 0, 1, 0, 0, 0}`，`keep_mask=0x0B`。

> 说明：`bossKillShake` 的 6 个调用点中只有 `0x026E472D` 属于 BOSS 击杀链；源码仍保留返回地址过滤 `retaddr == 0x026E472D` 的实现，供需要时单独启用，默认关闭。

## 3. 稳定性架构

1. **延迟装钩**：`collector_thread` 启动后先等进程 ≥2.5s，再等玩家全局 `0x043F7050` 可读且稳定 1s，才调用 `hooks_install`，避开游戏加载/登录阶段。
2. **安全改写代码页**：
   - `CreateToolhelp32Snapshot` 枚举并暂停本进程其它线程；
   - `GetThreadContext` 检查所有线程 `EIP` 不在 `[target, target+hookLen)`；
   - 写入 `E9 rel32 + NOP` 后 `FlushInstructionCache` 并回读校验；校验失败还原；
   - 任一线程打开/挂起失败或目标写失败：跳过该 hook，不影响其它 hook。
3. **RX trampoline**：`VirtualAlloc` 以 `PAGE_READWRITE` 写入 trampoline，随后 `VirtualProtect` 为 `PAGE_EXECUTE_READ`，不保留 RWX 页。
4. **签名校验**：安装前检查页可执行、目标不是 `E9/EB`（已被其它 hook 占用）、完整序言逐字节匹配；不符即 REFUSE。
5. **FONT 分类修正**：`a6 &= 0xFF`；`a6 & 0x40` 是独立文本路径，直接跳过；再按 6 位优先级计数。
6. **怪物死亡判定**：每次读取当前玩家全局，不使用过期缓存。
7. **卸载安全恢复**：shutdown 时用同一安全写回流程恢复原字节。

## 4. 构建

工具链：i686 GCC（MinGW-w64 / w64devkit 16.2.0 均可）。

```text
build_hook_stable.bat [full-path-to-i686-w64-mingw32-gcc.exe]
```

等价命令：

```text
i686-w64-mingw32-gcc.exe -m32 -O2 -ffreestanding -fno-builtin -fno-stack-protector
  -Wall -Wextra -Wno-unused-parameter -nostdlib
  -Wl,--entry=_DllMain@12 -o release\DfoVibrationJP.dll
  dfovib.c hooks.c hooks_asm.s -I. -shared -luser32 -lkernel32
```

注意：`-ffreestanding -fno-builtin` 用于避免 GCC 把自写 `memcpy/memset` 识别成库函数造成递归；`-fno-stack-protector` 避免引入 `__stack_chk_fail`。

已知警告：`vib_poll_move` 中 `*(float *)&px` 触发 `-Wstrict-aliasing`，属旧代码写法，不影响运行。

产物（2026-12-23 本机）：38,174 B，SHA256 `1be1a1edda1e8410f4b5cfa9c76c2028ad891cd1e0db5ee55c7559d8fd6208e6`（v3.0.2，build 路径不同哈希会变）。导入仅 `KERNEL32.dll`，导出 `AradPluginInitializeV1 / AradPluginShutdownV1 / VibPluginLoaded / VibPluginDeinit`。

## 5. 测试状态

- **合成测试**（`tests/test_hook_install.c`）：映射模拟目标页，验证 `monsterDeath / bossKillShake / seasonShakeBody` 延迟安装、安全改写、shutdown 恢复原字节；v3.0.1 测过 `result=3 active=1`，恢复为 `55 55 89`。
- **实机**：v3.0.0 在 90JP 客户端验证 `fontCreate / monsterDeath / seasonShakeBody` 安装成功，`KILL/TGTDIE` 事件正常产生，游戏正常退出无崩溃；v3.0.1 曾实机装 4 个 hook（含 bossKillShake）也成功（`result=4`）；v3.0.2 默认关闭 bossKillShake，待下一次上线确认 `result=3`。
- **未验证项**：`bossKillShake` 过滤版未实机打 Boss 验证（默认不装，不需要）；`shakeCore/shakeScreen/camSetter` 仍为诊断保留；评分/移动轮询仍走旧 hook 版逻辑。

## 6. 部署

- `<GAME_DIR>\DfoVibrationJP.dll`
- `<GAME_DIR>\MOD\手柄震动_90JP.zip`（DLL + version.json 3.0.2，sidecar 字节不变）
- mod-cache 两处：
  - `...\mod-cache\unified-sources\手柄震动_90JP\vibration\arad-extend-dll\当前插件\DfoVibrationJP.dll`
  - `...\mod-cache\dll\当前方案\arad-extend-dll\dofvib.jp-pack.vibration\DfoVibrationJP.dll`

回退备份：本地 `release_backup\DfoVibrationJP_v2.0.1_poll_20261223.dll`、`DfoVibrationJP_v3.0.0-hook_20261223.dll`、`DfoVibrationJP_v3.0.1-hook_20261223.dll`。
