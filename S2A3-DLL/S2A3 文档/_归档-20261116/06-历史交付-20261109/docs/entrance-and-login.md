# 入口服 / 频道服 / 登录：实测规格（70S2A3 参照）

> 来源：70S2A3 交付包用**官方 `df_channel_r` / `df_game_r` 与真 5.382 客户端对打**
> 得出的实测结论（`docs/FINDINGS.md` §22–§23、`work/chan_shim.py`、`work/parse03.py`）。
> 与本项目 `docs/protocol.md`（帧格式/密码图）、`docs/opcodes.md`（包名）、
> `docs/client-dispatch.md`（客户端收包）互补：本篇讲**入口侧与登录侧的字节级规格**。

---

## 1. 官方服务端是三段式

| 进程 | 角色 | 证据 |
|---|---|---|
| `df_channel_r` | 选角/频道，**很薄** | 符号只有 `ChannelService.obj` / `CheckThread.obj`；结构体只有 `tagCS_GET_SCRIPT` / `GET_GC_INFO` / `CHECK_SCRIPT_VERSION` / `NOTICE_CHANNEL_SERVER` |
| `df_bridge_r` | 频道服 ↔ 游戏服转发 | 官方包目录结构 |
| `df_game_r` | 世界/副本，563 个 noti 枚举 | 见 `opcodes.md` |

**含义**：角色选择发生在**频道服**，不是游戏服。这解释了一个大问题（见 §6）。

---

## 2. 入口服密钥派生（重要，易错）

会话缓冲的前 16 字节就是 AES 密钥：

```
key16 = 0x0c 包 payload[4:20]
      = ASCII 时间戳 14 字节 + 0x00 0x00
      例：b"20261107205846\x00\x00"

算法 = AES-128-ECB（无 IV、无填充）
```

- 官方 `0x0c` 里的时间戳是**频道服启动时刻**，**不随连接变化**
  （日志 `In onCS_CONNECT / Key 20261107205846`，重启才变）；
- `0x0a` 包体 = `zlib(AES(明文 channel_info.etc 脚本))`；
  解开是 `[dungeon]` / `[server]` 段的可读脚本，尾部补 0；
- `0x06` 回包（32 B）同 key 解密 = `01 00 00 00 35 39 00 …`
  （字节 0 = 标志、字节 4..5 = ASCII `"59"`、其余 0）。

> **注意区分**：这是**入口服**的会话密钥。
> 游戏服的 C→S 包体用的是固定密钥 `7:;:78675;51;385`（见 `protocol.md`），两者不同。

---

## 3. 入口服命令集（官方只有 4 条）

```
onCS_CONNECT             = 0x0B
onCS_CHECK_SCRIPT_VERSION= 0x05
onCS_GET_SCRIPT          = 0x09
onCS_ASK_CHANNEL_INFO    = 0x01
```

实测映射（扫 0x00–0xFF）：

| C→S | S→C | 说明 |
|---|---|---|
| `0x0B` | `0x0C` | 连接/会话 |
| `0x05` | `0x06` | 脚本版本 |
| `0x09` | `0x0A` | 取脚本 |
| `0x01` | `0x03` | 取频道列表 |
| **`0x11`** | **无任何回包** | 5.382 客户端实际发的是它 |

**这就是官方服务端配不上 5.382 客户端的真正原因**：客户端发 `0x11`，
官方频道服命令表里没有 `0x11`，日志 `OnRead` 后直接 `recv empty?=1`。

> 扫描时注意：`0xFC–0xFF` 会把 `df_channel_r` 打崩，慎用。

---

## 4. 频道列表：`0x03`（官方，128 B）vs `0x12`（5.382 要的，64 B）

### 4.1 官方 `0x03` 明文结构

```
0x00  u32         = 1
0x04  char[16]    服名 "siroco"
0x14  u32         = 0
0x18  u32         频道数 N（实测 2）
0x1C  记录 × N    每条 48 字节：
      +0x00 char[8]   频道名 "#ch.11"
      +0x08 u64       ?（固定 e046d4f7287139a6）
      +0x10 u32       ?（4fa50408）
      +0x14 u32       MAX（600）
      +0x18 u32       ?
      +0x1C char[16]  游戏服 IP "127.0.0.1"（后跟 6 字节残留）
      +0x2C u32       游戏服端口（10011 / 10052）
```

### 4.2 5.382 客户端要的 `0x12`（64 B 单条）

```
[0]     = 1
[2]     = 1
[6:12]  频道名
[26]    = 100
[34:50] 游戏服 IP
[50:54] 游戏服端口（u32 LE）
```

### 4.3 垫片做法（已验证可用）

`work/chan_shim.py`：

- C→S：`0x11` 改写成 `0x01`（负载原样，官方不解析它）；
- S→C：用 `0x03` 解密后的第一条频道合成 `0x12`（zlib + AES，key 同上）。

**实测结果**：真客户端正常显示 `ch11-格兰之森（推荐新手用户进入）`，并能点「游戏开始」。

---

## 5. 游戏服接入：两个字节级陷阱

### 5.1 `system_monitoring_ip` 会让本机连接被静默踢掉

`AcceptThread::dispatch`（`0x857CC5A`）accept 之后第一道检查：

```c
if (strcmp(inet_ntoa(peer_ip), env->get_system_monitoring_ip()) == 0)
    close(sock);                 // 静默关闭，不发任何字节
```

`get_system_monitoring_ip()`（`0x857F436`）返回 `CEnvironment + 0x2A8`，
配置键 **`system_monitoring_ip`**，缺省就是 `127.0.0.1`
→ 本机客户端被当成「监控连接」直接踢掉（游戏服日志无任何记录）。

修复（`cfg/siroco11.cfg`）：

```ini
system_monitoring_ip = 10.9.9.9
```

> 注意：`udp_ip_of_monitor` 是**另一个**键，改它没用。

### 5.2 游戏服首包：官方 432 B vs 客户端要 465 B

| | 官方 70S2 | 5.382 客户端接受 |
|---|---|---|
| 总长 | 432 | **465** |
| 头 | 15 B（kind=0, op=1, len=432） | 15 B（kind=0, op=1, len=465） |
| 体 | 417 B，**g7 编码** | 450 B，`g7_encode(全零)` = 450 × `0xD6` |

官方体解码后：偏移 **338** 出现 `ch.11`、偏移 **366** 出现 `127.0.0.1`
→ 是 2013 式定长结构（前面是密钥表）。

把官方首包替换成 465 B 形态后，**客户端立刻发出 LOGIN**（`op=1`，61 B）——
这是两端第一次真正对上话。

---

## 6. 为什么角色列表在"选角会话"里收不到（架构级原因）

把 `docs/opcodes.md` 的 25 项黑名单和 §1 的三段式放在一起：

1. 那 25 项被拒的**全是「世界态文档」**：USERINFO / ITEM_LIST / SKILLINFO /
   QUEST_LIST / START_GAME / DUNGEON_INFO / START_MAP / EXP / PLAY_RESULT …
2. 放行的 358 项几乎都是**事件/通知类**；
3. 拒绝表在**连接建立瞬间**就定了（登录回包还没发时 sweep 结果已一致），
   与登录、与任何服务端内容无关；
4. 官方 563 项 noti 枚举里**没有** `CHARACTER_LIST` / `ROLE_LIST`。

→ **最自洽的解释：这 25 个「世界态文档」只在「世界会话」里被接收；
我们是在「选角/频道会话」上塞世界态文档，所以必然被拒。**
官方的选角角色列表走的是**频道协议**（另一套报文），不是 noti2。

> 自研服务端用 noti2 能显示角色列表，是因为 **FORCE_GATE 补丁**绕过了这道
> "会话类型检查"，而 noti2 的 handler 恰好有 subtype 2 能解析这份包体。
> 「能解析」不等于「选角阶段它就是收这个的」。

---

## 7. 游戏服 LOGIN：官方要 Garena RSA 令牌（无法伪造）

`DisPatcher_Login::dispatch_sig` @ `0x81E8C78`：

```c
if (user->get_state() != 1) { 发 op=3 拒绝; return; }
get_int(a);          if (!a || a > 0xE10) return;
get_int(len);        if (!ok) return;              // 令牌长度
get_str(token,0x801,len); if (!ok) return;         // 令牌字符串
if (Taiwan::AuthGarenaToken::decrypt(token,len,&garena_auth)) return;   // 失败即中止
… 之后才是 int/str/int/str/byte/int/binary(密码块) …
… Dispatcher_MouseRegister::decryptPassword / checkValiedPassword …
… MsgQueueMgr::put(2, SIG_LOGIN_DATA) → DB 查账号 …
```

`AuthGarenaToken::decrypt` @ `0x81731F2` = `base64_decode` → `COpensslRSA::Decrypt`，
用的是启动时加载的 `publickey.pem`。

→ **令牌由 Garena 私钥签发，5.382 客户端发不出、第三方也伪造不了。**

实测现象吻合（真客户端 + 465 B 首包）：

```
C→S op=1   61B   48B 体，AES 解开 =
                  01 00 00 00 31 01 00 00 00 31 00 08 00 00 00 f2 03 22 cf
                  10 4e 91 d0 22 67 32 01 68 a4 ff 02 02 00 00 ac 1d f0 01
                  00 00 00 00 00 00 00 00 00
S→C op=199 31B   NOTIPACKET_DISCONNECT_REASON
C→S op=314 29B   CMD_DISCONNECT_LINK_CHARAC
游戏服日志：CUser::DisConnSig ... from (4) m_id[0] uid[7]
```

即官方在令牌/字段处就失败，根本走不到账号校验（`m_id[0]`）。

---

## 8. init 体：不是长度问题，是结构问题

| init 形态 | 包长 | 客户端反应 |
|---|---|---|
| `zero`（450 × `0xD6`） | 465 | ✅ 发 LOGIN；但弹一次 `Different from server's cmd and noti packet count` |
| `notice`（S4A12 通知体，cmd=278/noti=258） | 75 | ❌ 不发 LOGIN，改发 `cmd 236 POWER_WAR_PROCESS_INFO` 后退出 |
| `notice450`（同体补零到 450） | 465 | ❌ 同上 |

结论：5.382 的 noti1 是**定长二进制结构**（无 `READ_BLOCK`/字符串读），
S4A12 那套是变长 `DStr` 结构；换结构会把客户端上行状态带偏。

在 450 B 体内偏移 4/8/12/13/18/22 写计数也都无效（上行不坏、提示照旧），
判定点在 VMP 里。**那句提示无解，但它只是一个可点「确认」的弹窗，不阻止 LOGIN。**

---

## 9. 判定表（官方 70S2A3 能否当 5.382 的宿主）

| 层 | 状态 |
|---|---|
| 传输 / 分帧 / 端口 | ✅ 通 |
| 入口握手 `0x0B`/`0x05`/`0x09` | ✅ 通 |
| 负载加密（时间戳密钥） | ✅ 同源 |
| 频道列表 `0x0A` + `0x11`→`0x12` | ✅ 垫片桥通（真客户端可见频道、可选服） |
| 游戏服 TCP 接入 | ✅ 需改 `system_monitoring_ip` |
| 游戏服首包 | ✅ 垫片替换 432→465 后可过 |
| 游戏服 LOGIN | ❌ 官方走 Garena RSA 令牌，**无法满足、无法伪造** |
| 之后（USERINFO / 门控 / PVF） | 未触及；25 项黑名单仍是更大障碍 |

**结论：官方 70S2A3 服务端不能作为 5.382 的宿主**（除非破解 Garena 私钥或大改登录链路）。
它更适合当**协议字典/参照物**——包名枚举、init 结构、`0x03` 记录格式、各 handler 名字
都是从中取得的。

---

## 10. 与本项目其它文档的关系

| 主题 | 在哪 |
|---|---|
| 帧格式、校验和、14 图密码 | `docs/protocol.md` |
| 563 noti + 607 cmd 官方名、25 项黑名单 | `docs/opcodes.md` |
| 客户端内部如何分发 | `docs/client-dispatch.md` |
| **入口/频道/登录的字节级规格（本篇）** | `docs/entrance-and-login.md` |
| 自研服务端怎么把客户端跑进游戏 | `docs/login-chain-70s2a3.md` |
