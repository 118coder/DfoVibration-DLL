# 登录链打通记录（70S2A3 交付包，2026-11-09）

> 结论：**客户端已能真正进游戏**（画面为游戏内场景 + 帐号金库/物品栏 UI）。
> 这是本项目第一次把客户端推到"进世界"阶段——之前所有运行时观测都卡在登录前。

---

## 1. 可复现步骤（实测通过）

### 1.1 服务端（自研 Python，无需 MySQL/代理）

```powershell
cd <USERPROFILE>\Desktop\70S2A3-交付-20261109\server
<py> server.py --client 5382 --entrance-port 7001 --game-port 7002 `
  --game-ip 127.0.0.1 --role test01 `
  --key-file "_probe\real_keytable.bin" `
  --client-dir "<USERPROFILE>\Desktop\70S2A3-交付-20261109\client"
```

`<py>` 用 `DNF一键包\python\python.exe`（3.12.14，含 `cryptography 50.0.2` / `numpy 2.3.5`）。
服务端起三个端口：`7001` 入口、`7002` 游戏、`7003` GM。

依赖已在源码里核对：`crypto.py` 只用 `cryptography` + 自带的 `blowfish_tables.py`
（纯 Python Blowfish 表），**不需要 pycryptodome**。

### 1.2 客户端

```powershell
cd <USERPROFILE>\Desktop\70S2A3-交付-20261109\client
DNF_unpacked.exe "99?127.0.0.1?7001?1?1?01?1?0?0?0?0?1?9n2b1c8r3w8y?0?0?19847"
```

**必须**在客户端运行后立刻打门控补丁（否则角色列表会被丢弃）：

```powershell
<python> server\_probe\_retired_patches\force_gate.py <客户端 pid>
# 输出 FORCE_GATE OK: jne@0x414419 -> nop
```

补丁只改进程内存：`0x414419` 的 `0F 85 00 01 00 00` → 6 × `0x90`。

### 1.3 进入游戏

启动后约 20 秒，客户端自动完成 登录 → 角色列表 → 选角 → 进世界，
无需任何手动操作。实测服务端与客户端在 `7002` 上双向 Established。

---

## 2. 关键发现：`nengine.dll` 在游戏内**也不加载**

进了游戏仍然只有 120 个模块，`nengine.dll` / `antisvr` 都不在列表里
（Frida `Process.enumerateModules()` 实测；`tasklist /m` 对 32 位进程不可靠，只报 6 个 WOW64 模块）。

已加载的相关模块：

```
DNF_unpacked.exe  0x400000  53235712
RS.dll            0x10000000  126976
fmod.dll          0x03ea0000  614400
TenCaptcha.dll    0x312c0000 6144000
TerSafe.dll       —          —
d3d8.dll / DDRAW.dll / DINPUT8.dll  ← 渲染与输入
```

配合之前的三个否定测试（导入表无 `nengine.dll`、字符串无 `nengine`、
`nengine.dll` 机器码签名在主程序里 0 命中），结论是：

> **引擎是静态编译进 `DNF_unpacked.exe` 的**；
> 发布目录里的 `nengine.dll`（651,264 B，与主程序同源构建）是给工具/编辑器用的。

**因此**：原计划"Frida hook `nengine.dll` 的 `CNAni::Create` 拿真实帧数"**不成立**，
必须在 `DNF_unpacked.exe` 内部找等价代码。

---

## 3. 现在能做但之前做不到的事

| 能力 | 之前 | 现在 |
|---|---|---|
| 客户端进世界 | ❌ 卡在登录 | ✅ 已进游戏 |
| Frida 附加 | 可附加但无意义（没进世界） | ✅ 120 模块、渲染运行中 |
| 观察 `.ani` 加载 | 不可能 | 可在活进程里扫内存/下断点 |
| 观察战斗数值 | 不可能 | 可能（需要先定位函数） |

已确认可用的探针（本轮新写，在 `tools/`）：

- `frida_mods.py <pid>` —— 枚举模块
- `frida_memscan.py <pid>` —— 按模式扫内存
- `frida_peek.py <pid> <hexaddr>` —— dump 指定地址附近并自动识别 `.ani` 头

内存扫描实测：`Character/Swordman`、`Monster/`、`Effect/` 等路径串大量存在，
但命中的是**脚本文本与名称池**（例如在 `0xECB9019` 处是脚本里反引号包裹的
``` `PassiveObject/Character/Swordman/Animation/WaveEye/Claw1.ani` ```），
尚未定位到 `.ani` 的二进制缓冲区。**第 27 轮查明原因**：全部可读区 1,137 MB 扫描 + 堆分配钩子都零命中，因为当前只到「选图界面」，角色未渲染，`.ani` 根本没被加载（详见 `formats/ani.md` §2.13–2.14）。

---

## 4. 下一步（按性价比）

1. **定位 `.ani` 解析函数**：在活进程里找一个已加载的 `.ani` 缓冲区 →
   用 PAGE_GUARD / 硬件断点捕获读取它的指令 → 得到解析器入口。
   拿到后即可确定"帧数从哪来"，一次解决 `.ani` 剩余 9.9%。
2. **挖 70S2A3 的逆向总账**：`docs\FINDINGS.md`（1,488 行 / 66 KB）与
   `server\_probe\`（75 个探针脚本）里有大量已验证地址：
   opcode handler 表 `0x0153BD70`、分发点 `0x0043D6B7`、
   教程状态机 `0x1AB7E10` / `0x1AB7E3F`、G7 变换 `0xB590D0`、门控 `0xE87AF0` 等。
   这些应并入本项目的 `docs/protocol.md` 与 `docs/engine-internals.md`。
3. 采 70S2A3 的 `noti29` 真实布局（他们已从 Ghidra 反编译 `0x45B1E0` 得出字段顺序），
   与本项目协议文档交叉校验。
