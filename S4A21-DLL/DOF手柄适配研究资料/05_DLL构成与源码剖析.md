# 05 R2 源码结构与职责

| 文件 | 职责 |
|---|---|
| `src/s4a21_addrs.h` | **唯一**的地址/签名/偏移定义；换版本只改这里 |
| `src/hooks.c` | inline hook 引擎、10 个事件源、槽评分轮询、崩溃取证对接 |
| `src/hooks_asm.s` | 9 个 PEEK 桩 + 1 个 REPL 桩（dstr，已禁用） |
| `src/hooks.h` | 两边交界声明 |
| `src/dfovib.c` | 日志、共享内存环、采集线程、导出、DllMain、ini 配置 |
| `src/vib_crash.c` | VEH + UEF，写日志并回溯 |
| `src/common/vib_protocol.h` | **跨进程 ABI**，字段顺序/大小不可改 |
| `tests/hooktest_host.c` | 假客户端：按真 VA 铺最小镜像，验证装钩与事件 |
| `tests/callconv.s` | 精确模拟 thiscall/cdecl 调用约定 |
| `build_r2.py` | 构建（E 盘缓存，自动清理） |
| `deploy_r2.bat` | 部署到 `E://Game//S4A21_CN` |

## 关键不变量

- `VibEvent` 必须 16 字节，`VibShm` 布局不能改（有 `_Static_assert`）。
- 采集回调跑在游戏线程：只许定长运算 + 一次环写入，禁止 Sleep/文件 I/O/加锁等待。
- 探针序号必须和汇编里 `_g_tramp + N*4` 一致（有 `_Static_assert`）。
