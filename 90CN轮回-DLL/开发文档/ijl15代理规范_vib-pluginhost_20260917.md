# ijl15.dll 代理规范（vib-pluginhost）

> **用途**：90CN 客户端启动期挂载链的权威规范。任何后续要往游戏里挂 DLL、要改代理、要排查挂载问题的人，先读本文。
> **现役版本**：vib-pluginhost-1（md5 `20c9ee58`，2026-09-17 部署并实测通过，标 **稳定版**）。
> **源码**：`DLL源码\ijl15_proxy\`；发行包：`发布包\ijl15_proxy_vib-pluginhost-1_20260917.zip`。
> **纪律来源**：vib-mod skill（意图先行 / 一次一事四步闭环 / 字节级验证 / 备份回退）。

---

## 一、背景与定位

90CN 客户端（`DNF.exe`，md5 `02f218b6`，加壳）**静态导入 `ijl15.dll` 的序号 2/3/5**（= ijlInit/ijlFree/ijlWrite），
所以 ijl15.dll 在进程启动期**必然**被加载——这是整个客户端唯一稳定的自加载入口。

服务端原版代理（md5 `e9365dd7`）的行为（二进制 + `ijl15_proxy.log` 实证）：

```
进程 attach
  → 日志(self/exe/cmdline/cwd)
  → LoadLibraryW(<游戏目录>\ijl15_real.dll)   ← 真·Intel IJL，游戏 JPEG 解码用
  → 解析 6 个导出（转发）
  → LoadLibraryW(<游戏目录>\90CN.dll)          ← 私服客户端补丁（写死，无配置）
  → done
```

原版代理把"要挂什么"写死成单个 `90CN.dll` 宽字符串（无配置/列表/环境变量），扩展性为零。
**自写代理 vib-pluginhost-1 在逐位复刻上述行为的基础上，把"加载 90CN.dll"升级为"按 `ijl15_plugins.ini` 列表逐个加载"**，
从此装新 DLL = ini 加一行，永不再编译。

## 二、现役链路（部署形态）

```
DNF.exe（静态导入 ijl15.dll 序号 2/3/5）
  └─ ijl15.dll        ← 自写代理 vib-pluginhost-1（md5 20c9ee58）
       ├─ ijl15_real.dll   ← 服务端原版真 IJL（md5 4fc074c3），6 导出转发
       └─ ijl15_plugins.ini
            1=90CN.dll         ← 私服补丁（服务端二进制，不许改）
            2=DfoVibration.dll ← 震动采集 DLL（v7.0）
            3=…（以后加 DLL 就加行）
```

- 文件全部在游戏目录；ini 按**文件顺序**加载，失败只记日志不阻断。
- 服务端以后直发新版 90CN.dll 照常被加载，**ini 不用改**；我们的代理也不受他们发版影响。
- 宿主（SorahkDFO）的 auto_inject 与本链兼容：DLL 已在进程内时，同路径 LoadLibrary 是 no-op。

## 三、硬约束（改任何一行前必读，违反 = 崩游戏）

1. **导出面不可变**：恰好 6 个导出，名字与序号固定
   `1=ijlGetLibVersion, 2=ijlInit, 3=ijlFree, 4=ijlRead, 5=ijlWrite, 6=ijlErrorStr`。
   游戏按**序号**导入 2/3/5——序号错位 = 启动即崩。新增导出可以在 7+ 追加，但**没有任何必要**。
2. **thunk 写法**：每个导出 = `FF 25 <abs32>` 内存间接 jmp（源码里用 `.byte 0xFF,0x25; .long _g_slotN`
   显式编码，**不要**依赖汇编器对 `[sym]` 的寻址选择），跳到 `.data` 里的槽位；槽位由 attach 期按名
   `GetProcAddress(ijl15_real.dll, 同名)` 填充。thunk 绝不碰任何寄存器（jmp 进真函数，调用约定自然正确）。
3. **基重定位必须保留**：`FF 25` 是绝对地址，靠 PE `.reloc` 在不同加载基址下修正——验证脚本强制检查。
4. **导入表只许 kernel32**：`-nostdlib` 自写入口（`_dll_startup@12`），CRT 功能全部自实现。
   原因：① 与原版一致，零新增运行时依赖（老系统没有 UCRT 也照跑）；② llvm-mingw 的 `-static`
   **不**包含 C 静态库（只静态 C++/unwind），别指望它。需要自提供：`memset/memcpy/strlen/wcslen`
   （clang 会把手写循环识别成这些库调用，缺了就链接失败）、格式化器、宽串助手。
5. **加载失败永不阻断**：任何 LoadLibrary/解析失败 → 记日志继续。游戏本体（JPEG 转发）永远第一优先。
6. **ini 缺失/为空 → 回退只加载 90CN.dll**（原版行为兜底，服务端流程永不破）；
   列表里没有 90CN.dll → 打 warn 行（私服补丁功能将缺失）。
7. **顺序**：真 IJL 最先加载并填充槽位；90CN.dll 尽量靠前（它是补丁主体）；其它 DLL 排后面。
8. **路径全 W API**（`GetModuleFileNameW/LoadLibraryW/CreateFileW`），中文游戏目录安全；
   自身目录从 `GetModuleFileNameW(self)` 派生（含尾反斜杠），ini/日志/插件路径都相对它。
9. **日志**：沿用 `ijl15_proxy.log` 文件名与原版行格式
   `[yyyy-MM-dd HH:mm:ss.mmm] [pid=N tid=N] msg`，另加一行 `proxy build=vib-pluginhost-N` 构建标记。
   注意 `%p` 由自实现格式化器补 `0x` 前缀，格式串里**别再**手写 `0x`（会出 `0x0x...`）。
10. **attach 期只做加载与日志**：代理自身不建线程、不 hook、不做重活——重活是各被加载 DLL 自己的事
    （90CN.dll 自带线程；DfoVibration.dll 自带 1s 延迟 + 30s/n2500 双门控）。
11. **编译参数**：`-m32 -O2 -Wall -Wextra -fno-builtin -nostdlib -shared -Wl,-e,_dll_startup@12 -lkernel32`，
    加 `.def` 固定序号。`-fno-builtin` 必须有（否则 clang 优化时再次引出 CRT 库调用导致链接失败）。

## 四、构建 → 验证 → 部署（四步闭环，一次一变量）

```bat
cd DLL源码\ijl15_proxy
cmd //c build_proxy.bat          rem → DLL源码\release\ijl15.dll（零警告）
python ..\..\work\verify_ijl15_proxy.py    rem → 全 PASS
tasklist | findstr /i DNF.exe    rem → 必须未运行
copy /Y ..\release\ijl15.dll <GAME_DIR>
```

**字节级验证清单**（`work\verify_ijl15_proxy.py`，任何改动后必须全 PASS）：

1. 机器 i386、导出 dllname=ijl15.dll、6 导出名/序号与上表逐一相等；
2. 每个 thunk 首指令 = `FF 25`，6 个槽位地址**连续 +4** 且落在 `.data`；
3. 关键串在位（窄：build 标记/日志串/warn 串；宽：`ijl15_real.dll`/`90CN.dll`/`ijl15_plugins.ini` 的 UTF-16LE）；
4. 导入表 == `kernel32.dll`（多出任何 api-ms-* 都算失败）；
5. 基重定位表存在；入口点非零。

**运行时冒烟**（不开游戏）：32 位测试宿主（`smoke\testhost.c`，LLVM-MinGW 编译）LoadLibrary 后
调 `ijlGetLibVersion()`——返回真 IJL 的值 = 转发链端到端通。注意 64 位 Python/ctypes **加载不了** 32 位 DLL
（WinError 193），必须用 32 位宿主。判定金标准：日志里 6 个 `ordinal=N proc=0x6002xxxx` 与原版游戏日志
**逐位一致**（0x6002b110 / 0x60028a60 / 0x600291f0 / 0x60029be0 / 0x6002a700 / 0x6002b120）。

## 五、部署文件与回退

| 游戏目录文件 | 身份 | 说明 |
|---|---|---|
| `ijl15.dll` | **vib-pluginhost-1**（`20c9ee58`） | 自写代理，2026-09-17 部署，**稳定版** |
| `ijl15_plugins.ini` | 插件列表 | UTF-8 无 BOM；注释任意；条目在 `[plugins]` 节 |
| `ijl15_real.dll` | 服务端原版（`4fc074c3`） | 真 IJL，不动 |
| `90CN.dll` | 服务端补丁（他们发版就更新） | 我们的代理照常加载它 |

回退（30 秒）：先 `tasklist` 确认 DNF.exe 未运行，然后

```bat
copy /Y "<GAME_DIR> LX\DfoVibration_90CN\release_backup\ijl15_proxy_current\ijl15.dll" <GAME_DIR>
```

原版代理（`e9365dd7`）行为 = 只挂 90CN.dll，振动 DLL 需宿主 auto_inject（同样可用）。

## 六、扩展指南

**装一个新 DLL**（最常见，零编译）：

```ini
[plugins]
1=90CN.dll
2=DfoVibration.dll
3=你的新DLL.dll
```

只认 `[plugins]` 节内 `N=名字.dll` 行；UTF-8（无 BOM）/ANSI(GBK) 均可，UTF-16 ini 不支持（走回退，别用）。

**改代理本身**：改 `src/proxy.c` → 走第四节四步闭环 → 版本号递增（build 标记与日志里都体现）→
入库 `release_backup\ijl15_vibproxy_vN\`（dll+ini+src+verify）→ 更新本文档头部"现役版本"。
**导出面、thunk 编码、导入表 kernel32-only、失败不阻断四条硬约束不许碰。**

**版本发布到别的机器**：带 `ijl15.dll` + `ijl15_plugins.ini` 两个文件即可；目标游戏目录须有
`ijl15_real.dll` 与 `90CN.dll`（缺失会被日志点名，游戏本体不受影响——JPEG 转发失败除外，那是真 IJL 的事）。

## 七、踩坑实录（后人免踩）

1. **llvm-mingw `-static` 不含 C 运行库**：只静态 libc++/libunwind，CRT 仍动态（api-ms-* 导入）。
   要 kernel32-only 只能 `-nostdlib` + 自实现。
2. **clang 循环习惯用法**：手写的 memset/strlen 类循环会被优化成对 `_memset/_strlen/_wcslen` 的库调用，
   `-nostdlib` 下直接链接失败——必须自己提供这四个符号 + `-fno-builtin`。
3. **ld 的 .def `名=内部名` 会再加一层下划线**（i386 找 `__sym`）→ 用裸写法 `导出名 @序号`，ld 自动加前导下划线。
4. **GAS 对 `jmp dword ptr [sym]` 的寻址模式有歧义** → thunk 一律 `.byte 0xFF,0x25; .long sym` 显式编码。
5. **WriteFile 的 lpNumberOfBytesWritten 传 NULL** 文档上不允许（无 overlapped 时）→ 传实变量。
6. **64 位进程加载 32 位 DLL = WinError 193**——冒烟测试必须 32 位宿主。
7. **查"游戏加不加载某 DLL"要用静态导入表 + 全文件宽字符串双证据**：本项目曾以为可挂
   `xinput9_1_0.dll`（第二代理），pefile 证明 DNF.exe 导入表和宽字符串都没有它 → 路线死刑。
8. **判断代理行为靠"二进制宽字符串穷举 + 代理自产日志"**：原版代理没有源码，但其全部行为
   （两个模块名 + 日志格式 + 6 序号解析）都能从这两样里逐位复原。

## 八、关键事实存档

| 项 | 值 |
|---|---|
| 原版代理 md5 | `e9365dd7c2e5a21b26f2d2822257a76c`（备份：`release_backup\ijl15_proxy_current\`） |
| 现役代理 md5 | `20c9ee58cd70021b44f71742abf3c86a`（22528 字节，vib-pluginhost-1，**稳定版**） |
| 真 IJL md5 | `4fc074c3c6cf290bb2c11e5c31c97b27` |
| DNF.exe 对 ijl15 的导入 | 序号 2/3/5（静态导入表） |
| 真 IJL 6 导出 RVA | GetLibVersion 0x2B110 / Init 0x28A60 / Free 0x291F0 / Read 0x29BE0 / Write 0x2A700 / ErrorStr 0x2B120 |
| 服务端源码仓库 | `<GAME_DIR>`（**不含 ijl15 代理源码**，只有 90CN.cpp 等 MSVC 工程） |
| 发行包 | `发布包\ijl15_proxy_vib-pluginhost-1_20260917.zip` |
