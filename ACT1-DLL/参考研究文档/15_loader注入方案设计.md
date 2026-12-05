# 15_老版本 loader 注入方案设计（无 us_extend_dll 的替代挂载）

> 状态：**v2 已验证+已编译（2026-08-31）**。SA-LOAD 侦察证实老版本无任何等价挂载机制
> （us_extend_dll/plugin/addon/DNF.ini 全 0 命中；LoadLibrary IAT 调用点 0 处）→ **自研 loader 为唯一路径**。
> 参考：1.5 版宿主软件架构（docs/阶段报告/05）——DLL 预留 `VibPluginLoaded` 注入契约。

## 一、目标

老版本游戏根目录 = `F:\A1\LMA1S-release\Client\`（无 us_extend_dll 机制）。
需要在**不动 DNF.exe、不影响游戏正常启动**的前提下，把 `DfoVibration_OLD.dll` 加载进游戏进程。

## 二、方案架构

```
DfoVibration_OLD_Loader.exe（独立 32 位 loader，用户在开始游戏前启动）
  ├─ 等待/查找 DNF.exe 进程（窗口标题 / 进程名 / PID 文件）
  ├─ OpenProcess(PROCESS_ALL_ACCESS)
  ├─ VirtualAllocEx 在游戏进程内分配内存，写入 DLL 全路径
  ├─ CreateRemoteThread(LoadLibraryA) → 触发 DllMain
  ├─ DLL 内 DllMain 启动 worker 线程 → 装 hook / 建共享内存
  ├─ GetProcAddress("VibPluginLoaded") 若导出则调用（通知宿主）
  └─ loader 退出或常驻（仅负责注入）
```

## 三、关键实现细节（老版本特殊性）

### 3.1 x86 注入（老版本 32 位进程）

| 事项 | 方案 |
|---|---|
| 架构匹配 | loader 必须是 **32 位**（x86）PE，才能注入 32 位进程 |
| LoadLibraryA 地址 | 从**游戏进程内 kernel32 基址**解析（远程 GetModuleHandle，或注入字节码自己找）|
| 写入内存 | VirtualAllocEx + WriteProcessMemory，路径 UTF-8/ANSI |
| 线程启动 | CreateRemoteThread 起始地址 = LoadLibraryA，参数 = 路径缓冲区 |
| 注入加固 | 失败重试 N 次；游戏重启自动重注入（loader 常驻轮询）|

### 3.2 与 1.5 版 DLL 的契约兼容
- DLL 保留导出 `VibPluginLoaded`（1.5 版已有此契约，宿主软件可直接复用源码）
- DLL 的 DllMain 不做重量级初始化（避免 loader lock），worker 线程延迟 1s 再装 hook（1.5 版已验证此模式）

### 3.3 宿主软件（可选组合）
- 方案 A（简洁）：loader 内置**宿主面板功能**（手柄映射/震动配置）——单 EXE 交付
- 方案 B（对齐 1.5）：loader 只注入，宿主 = Rust SorahkDFO 改造版（复用 1.5 源码）
- 推荐 A 先行（交付快），B 做二期

### 3.4 安全/兼容措施
- 注入前检查进程架构（IsWow64Process / PEB 解析）
- hook 地址校验：VirtualQuery 检查目标页可写（1.5 版 hooks.c 已有 target_writable）
- 版本漂移防护：DLL 启动时验证关键字节（首指令特征）不符则只读轮询不 hook

## 四、防杀软/兼容性备注
- CreateRemoteThread 注入可能被部分杀软拦截——官方委托项目，用户侧自担；提供"启动器拉起"模式：loader CreateProcess 挂起 DNF.exe → 注入 → ResumeThread（更可控，游戏由 loader 拉起，天然满足"先注入后启动"）

## 五、实现清单（已完成 ✅ 2026-08-31）
1. ✅ `inject_x86.c`：远程注入（OpenProcess/Alloc/Write/CreateRemoteThread 注入 + CreateProcess-SUSPENDED 启动器模式）
2. ✅ `loader_main.c`：进程轮询等待 + 注入（2s 间隔）+ 控制台；启动器模式带参数
3. ✅ `build_loader.bat` → `release\DfoVibration_OLD_Loader.exe`（84KB，32 位 x86 已验证）
4. ✅ `dfovib_old.c` / `hooks_old.c` / `hooks_old_asm.s` / `build_old.bat` → `release\DfoVibration_OLD.dll`（71KB，32 位 x86 已验证）
5. ⏳ 与 DLL 联调：注入后查日志 `worker start`（需游戏运行环境验证）
6. ⏳ 宿主软件（手柄映射/震动配置面板）：方案 A 单 EXE 二期 / 方案 B 复用 SorahkDFO 源码

---
（SA-LOAD 侦察已确认老版本无任何隐藏的 DLL 加载机制，loader 方案为唯一路径——已定案。）