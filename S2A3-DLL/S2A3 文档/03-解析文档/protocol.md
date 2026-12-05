# 网络协议规格

> 本文整理自用户研究包 `DNF一键包/docs`（`03_研究记录/协议规格.md`、
> `05_协议钥匙/密钥与算法总览.md`）与 `mock服务器/dnf/crypto.py`，
> 并在本项目里做了独立验证（见 §10）。
> 标注「✅ 实测」= 在真实服务端上验证过；「反汇编」= 来自二进制静态分析。

---

## 1. 拓扑与端口

| 段 | 端口 | 作用 |
|---|---|---|
| 入口服 | 7001 | 会话建立、通道列表、下发主密钥 |
| bridge | 7000 | 私服内部转发 |
| channel | 7001 | 同入口服 |
| game | 10011 | 游戏逻辑，包头 + 校验 + 14 图加密 |
| 代理 | 7005 | 客户端直连的 shim（`2_start_client.bat` 里 `127.0.0.1?7005`） |
| MySQL | 3306 | 账号与角色数据 |

客户端启动参数：`99?127.0.0.1?7005?1?1?01?1?0?0?0?0?1?9n2b1c8r3w8y?0?0?19847`

---

## 2. 游戏服包格式

### 2.1 C→S（13 字节头）

```
[0]      class      u8      客户端固定 1
[1:3]    opcode     u16 LE
[3:7]    length     i32 LE  含头总长
[7]      check      u8      校验字节（见 §3）
[8:11]   session    byte[3] 会话相关
[11:13]  seq        u16 LE
[13:]    body
```

### 2.2 S→C（15 字节头）

```
[0]      class      u8      0 = noti，1 = cmd
[1:3]    opcode     u16 LE
[3:7]    length     i32 LE
[7:11]   序列/校验相关
[11:15]  低 2 字节 seq，高 2 字节含校验 nibble
```

`dnf/protocol.py` 的 `parse_c2s / parse_s2c / build_c2s` 已实现并自测往返。

---

## 3. 包校验和（✅ 已破译，9/9 验证）

**多项式不是标准的 `0xEDB88320`，而是自定义的 `0x4DB89129`（反射形式）。**

```python
POLY = 0x4DB89129
TABLE = [0]*256
c, n = 1, 0x80
while n:
    c = (c >> 1) ^ (POLY if c & 1 else 0)
    for k in range(0, 0x100, n << 1):
        TABLE[n + k] = c ^ TABLE[k]
    n >>= 1

def crc32(seed, data):
    crc = (~seed) & 0xFFFFFFFF
    for b in data:
        crc = (crc >> 8) ^ TABLE[(crc ^ b) & 0xFF]
    return (~crc) & 0xFFFFFFFF

def checksum(seq, plaintext):
    c = crc32(0, struct.pack('<H', seq) + plaintext)
    return ((c & 0xFF) ^ ((c >> 8) & 0xFF) ^ ((c >> 16) & 0xFF)
            ^ ((c >> 24) & 0xFF) ^ 0x18) & 0xFF
```

要点：

* 覆盖范围是 **seq + 解密后的明文**，不是密文；
* 服务端先 `Cipher::Decrypt`（结果 memcpy 回 `buf+13`）再算 CRC；
* 因此包体长度必须是块大小的整数倍，否则解密失败、CRC 必然不匹配；
* 校验失败**只记日志不丢包**（软检查）。

9 帧实测全中：op1 `0xAF`、op4 `0xDD`、op8 `0x40`、op15 `0x24`、
op16 `0xC0`、op66 `0x5E`、op153 `0x69`、op236 `0x37`、op181 `0x4C`。

---

## 4. 14 图密码器与主密钥

### 4.1 选择规则

```c
Cipher::Encrypt(idx, in, len, out, &outlen)
    graph = graphs[idx % 14];
    len   = 补齐到 graph->GetBlockSize() 的整数倍;
```

**每个包只用一个图**，`idx = opcode % 14`。

### 4.2 14 个图与密钥切分

| idx | 类 | key 字节 | 块 | 状态 |
|---|---|---|---|---|
| 0 | CNCryptoShift | 8 | 4 | ✅ 每 4 字节 XOR `key[4:8]` |
| 1 | CNCryptoRijndael | 16 | 16 | ✅ AES-128-ECB |
| 2 | CNCryptoBlowFish | 56 | 8 | ✅ |
| 3 | CNCryptoRc6 | 60 | 16 | ✅ Neople 变体 |
| 4 | CNCryptoTwoFish | 32 | 16 | ❌ |
| 5 | CNCryptoTea | 16 | 16 | ✅ |
| 6 | CNCryptoKasumi | 16 | 8 | ❌ |
| 7 | CNCryptoXTea | 16 | 8 | ✅ |
| 8 | CNCryptoNoekeon | 16 | 16 | ❌ |
| 9 | CNCryptoKhazad | 16 | 8 | ❌ |
| 10 | CNCryptoCast5 | 16 | 8 | ✅ |
| 11 | CNCryptoSkipjack | 10 | 8 | ❌ |
| 12 | CNCryptoMulti2 | 40 | 8 | ❌ |
| 13 | CNCryptoAnubis | 16 | 16 | ❌ |
| | **合计** | **334** | | |

334 = CHANNELINFO 里下发的密钥表长度，两者吻合。

> **⚠ 实测边界（2026-11-09）**：14 图只覆盖「包长能被块长整除」的上行包。
> `op421 / op422 / op423` 这一族是「明文信封 + 逐包混淆载荷」，**不在 14 图体系内**：
> op422 的 body 长度同时出现 63 和 64（相邻差 1），任何固定块长的块密码都不可能满足
> `(len−o) % b == 0`。不要再拿 `opcode % 14` 去解 op42x。
> 证据与信封布局见 `op422-判决报告.md`。

### 4.3 主密钥来源

```
CHANNELINFO.body --G7 解码--> dec
dec[0:334] = 主密钥（按上表顺序切分）
```

服务端启动时用 `rand()%256` 逐字节生成，**每次重启都变**，通过 CHANNELINFO 下发。

### 4.4 RC6 是 Neople 变体（反汇编复原）

| 项 | 教科书 RC6 | 实际实现 |
|---|---|---|
| S 表 | 44 × u32 | **44 × u8** |
| S 初始化 | `0xB7E15163`, `+0x9E3779B9` | `0x63`, **`-0x47` mod 256** |
| 密钥装载 | 小端 | **大端** |
| 密钥长度 | 60B 全用 | 只取**前 32 字节** |
| 结构大小 | — | `malloc(0x4c)` = u32 key[8] + u8 S[44] |
| 轮数 / 块 | 20 / 16B | 20 / 16B |

地址：`rc6_key_setup @0x5ac489`、`rc6_block_encrypt @0x5ac5d2`、
`rc6_block_decrypt @0x5ac67a`、`CNCryptoRc6::Initialize @0x5a9098`。

`opcode 199 % 14 = 3` → RC6，用 `master[80:140]` 解出
`0a 00 00 00 cc 46 ad df 00…`；对 334 字节做全偏移扫描**只有 offset 80**
得到结构化明文，同一密文用教科书 RC6 解是乱码。

---

## 5. G7 编解码（下行 / CHANNELINFO）

```python
encode: wire  = rol2((plain ^ 0xB5) & 0xFF, 2)
decode: plain = ror2(wire, 2) ^ 0xB5
```

`0xD6` 解码为 `0x00`，因此"465 字节全 0xD6 的包体"就是 450 字节全零明文。

---

## 6. CHANNELINFO 首包

| 来源 | 长度 | 内容 |
|---|---|---|
| pack2（台服） | **438B** = 15 头 + 423 体 | G7 编码；`[0:334]` 主密钥，`[334:338]` 频道名长度，`[338:]` 频道名等 |
| 5.382 客户端要求 | **465B** = 15 头 + 450×`0xD6` | 全零明文 |

> 客户端收到 438B 会在 VMP 区崩溃（`BugTrace 0x00FE5EF5`）；
> 代理替换成 465B 后客户端能正常发登录包。

---

## 7. 入口服会话（7001）

| 客户端 | 服务端 | 说明 |
|---|---|---|
| `0x0B`（43B，含时间戳） | `op12`（47B） | 会话密钥 = 时间戳字符串，前 16 字节作 AES key |
| `0x05`（27B）+ 16B AES 块 | `op6`（43B） | 服务端用会话密钥 AES 加密 token 返回 |
| `0x09`（11B） | `op10`（约 7.5KB） | `zlib(aes(channel_info))`，含脚本版本 `59`、频道列表 |
| `0x11`（31B，正文 `diregie`） | 期望 `op18`（64B） | pack2 只对 `0x01` 回 `op3` |
| `0x01` | `op3`（16 或 80B 明文） | 频道 ack |

频道列表 64 字节结构（客户端解析位置）：

```
[0]    = 1
[2]    = 1
[6:12] = 频道名（如 "#ch.11"）
[26]   = 100（人数）
[34:43]= IP 字符串
[50:54]= 端口 u32 LE
```

---

## 8. 登录

### 8.1 pack2 / 台服（opcode 1）

```
u32 patch_time      ; 必须 <= 3600，超过判 "Invalid patch time"
u32 token_len
bytes token         ; ASCII base64
```

token = `base64(RSA_private_encrypt_PKCS1v15(payload))`，
payload 是 104 字节 `GarenaAuthData`：

| 偏移 | 类型 | 字段 |
|---|---|---|
| +0x00 | u32 | uid（经 ntohl） |
| +0x04 | char[] | uname |
| +0x24 | u32 | timeStamp |
| +0x28 | u16 | gcaType |
| +0x2a | u8 | goldMemberType |
| +0x2c | u8 | mobileAuth |
| +0x64 | u32 | patchTime |

服务端 `AuthGarenaToken::decrypt`：base64 解码 → `RSA_public_decrypt(padding=1)`
→ 长度 > 0x68 报错 → `memset(auth,0,104)` → `memcpy(auth, plain, len-1)`。

### 8.2 5.382 / 国服（opcode 1，48 字节明文）

```
01 00 00 00 | 31 | 01 00 00 00 | 31 | 00 | 08 00 00 00 |
F2 03 22 CF 10 4E 91 D0 | 22 67 32 01 68 A4 FF 02 | 02 00 |
00 C0 A8 C8 01 | 00×10
```

字段：`type=1`、账号 `"1"`、名字 `"1"`、8 字节会话值、`192.168.200.1`、尾部零。

**加密：固定密钥 AES-128-ECB，key = `7:;:78675;51;385`（ASCII）**，
来自 ACT5 服务端 `UpstreamCipher.DEFAULT_KEY`，客户端写死。

> 这套加密与 pack2 的 14 图体系**不兼容**——这是两者无法直接对接的根本原因之一。

---

## 9. opcode 对照与上行序列

| op | 5.382 客户端 | pack2 `DisPatcher_*` |
|---|---|---|
| 1 | LOGIN | Login |
| 2 | SET_UDP_IP_PORT | SetIP |
| 3 | Exit | Exit |
| 4 | 选角 | SelectCharac |
| 6 | — | DeleteCharac |
| 7 | 返回选人 | ReturnToSelectCharacter |
| 8 | GetUserInfo | GetUserInfo |
| 15 | 开始游戏 | StartGame |
| 16 | 选副本 | SelectDungeon |
| 118 | 反外挂 clientCheck | —（pack2 用 S→C 199） |

5.382 客户端真实上行序列（从模拟端 `runs/game/*.bin` 提取）：

| seq | op | 大小 | 包体明文 |
|---|---|---|---|
| 0 | 1 | 61B | 见 §8.2 |
| 1 | 181 | 61B | `80 00 04 00 0C 00 00 00 03 …` |
| 2 | 8 | 29B | `FF FF 02 00` + 12×00 |
| 8 | 4 | 29B | 16×00 |
| 9 | 66 | 13B | 空 |
| 10 | 15 | 13B | 空 |
| 11 | 16 | 29B | `10 27 00 00`（=10000，教程副本） |
| 12 | 153 | 29B | `03 00 00 00 01 00 00 00` |
| 13 | 236 | 29B | `00 02` |

---

## 10. 本项目内的独立验证

`dnf/protocol.py` 实现了包头、校验、G7、密钥切分，自测结果：

| 检查 | 结果 |
|---|---|
| 包构造→解析往返（class/opcode/length/check/session/seq/body） | ✅ 全部一致 |
| 校验字节与 `checksum(seq, body)` 一致 | ✅ |
| `g7_decode(g7_encode(x)) == x` | ✅ |
| `0xD6` → `0x00` | ✅ |
| 334 字节样本主密钥切分 | ✅ 14 段，长度合计 334 |
| `opcode 199 % 14 == 3` → `CNCryptoRc6` | ✅ 与文档一致 |
| `opcode 1 % 14 == 1` → `CNCryptoRijndael` | ✅ 与"登录走 AES-128"一致 |

包格式实测字节（`build_c2s(1, body, seq=7, session=11 22 33)`）：

```
01 01 00 21 00 00 00 30 11 22 33 07 00
 ↑  ↑     ↑           ↑  ↑        ↑
cls op   len=33     check session  seq
```

---

## 11. 已知阻塞（登录后断线）

* 服务端在登录失败/被踢时下发 **S→C opcode 199**（31B = 15 头 + 16 体）；
* `199 % 14 = 3` → RC6，解密得 `10 00 00 00 …`，首 dword = **10** =
  `CUser::DisConnSig(DISCONN_SIG=10, …)` 的断线原因 → **199 是断线通知，
  不是需要应答的 antibot 挑战**；
* 真正卡住登录的是 **Sanicova 反外挂 Key = -1**：
  `CUser::AntibotSend` → `libantisvrimport.dll` 的 `RecvBufferForEncrypt`
  返回 -1 → `CUser::Send` 失败 → 登录 dispatcher 返回非 0 → `DisConnSig(10)`；
* 会话断掉后服务端仍会每 30 秒尝试补发（日志 `CUser::AntibotSend ...
  send_packet() fail length(ID:199,LEN:31)`）。

---

## 12. 未完成项

> **opcode 名字与门控黑名单见 `docs/opcodes.md`**；客户端内部如何分发见 `docs/client-dispatch.md`。

| 项 | 状态 |
|---|---|
| 14 图中 7 个未实现（Twofish/Kasumi/Noekeon/Khazad/Skipjack/Multi2/Anubis） | ❌ 只影响使用对应 opcode 的包 |
| Sanicova 反外挂握手 | ❌ 未解，是登录卡死的根因 |
| 5.382 国服登录后的完整下行序列 | ❌ 只到 op2 |
| UDP（op2 SET_UDP_IP_PORT）实际用途 | ❌ 未验证 |

### 12.1 入口服 `op18`、游戏服 465B 版本包、Garena token —— 用户包里已有解法

第 22 轮核对 `DNF一键包/proxy/` 后确认，之前列为"未解"的三项其实**已有可用实现**：

| 问题 | 现成解法 | 做法 |
|---|---|---|
| 客户端 `0x11` 要频道列表，服务端只回 `op3(80B)` | **`shim2.py`** | 监听 `7005` → 转发 `7001`，把 `op3(80B)` 改写成客户端要的 `op18(64B)` |
| 游戏服首包不是 5.382 要的 465B 版本包 | **`gproxy2.py`** | 监听 `10050` → `10011`，把首包替换成 `15B 头(class=0, opcode=1, len=465) + 450×0xD6` |
| Garena 登录令牌 | **`token_forge.py`** | 用 `privatekey.pem` 对 `GarenaAuthData` 做 PKCS#1 v1.5 私钥"签名"，base64 后作为 token |

`token_forge.py` 的 payload 布局也已写明：

```
+0x00 u32  uid
+0x04 char uname[]
+0x24 u32  timeStamp
+0x28 u16  gcaType
+0x2a u8   goldMemberType
+0x2c u8   mobileAuth (==1)
+0x64 u32  patchTime
```

因此"登录链"这件事**不需要逆向**——需要的是把 `server + shim2 + gproxy2` 跑起来，
并让客户端用正确参数启动。

### 12.2 第一次拿到**真实流量**（第 22 轮，2026-11-09）

第 17 轮想抓流量时客户端一个字节都没发（卡在登录前）。本轮把服务栈拉起来后，
**客户端真的连上并跑完了入口服流程**，抓到了完整帧序列。
原始记录存于 `out/live_capture_20261109.txt`。

#### 入口服（客户端 → 7005 → 7001）

| 方向 | op | len | 说明 |
|---|---|---|---|
| C→S | `0x0B` | 43 | hello |
| S→C | `0x0C` | 47 | hello 应答，明文含时间戳 `20261109095 905` |
| C→S | `0x05` | 27 | — |
| S→C | `0x06` | 43 | — |
| C→S | `0x09` | 11 | — |
| S→C | `0x0A` | 7566 | 脚本/数据下发 |
| C→S | `0x11` | 31 | **明文账号**：`64 69 72 65 67 69 65` = `"diregie"` + 10×`0x01` |

`0x11` 的 body 结构（实测）：

```
00 11 1f 00 00 00 00 00 00 01   "diregie"   01 01 01 01 01 01 01 01 01 01
```

即 13 字节头 + 账号串 + 一串 `0x01`。

#### 游戏服（客户端 → 10050 → 10011）

代理把首包 438B 换成 465B 后，客户端发出登录包：

```
01 01 00 3d 00 00 00   头：class=0x01, op=0x0001, len=61
c4 cc 63 f2 00 00 02 34 5c de 5f 50 06 46 c4 06
47 fd eb 61 8c d6 d1 2f 9c 87 7b 27 b9 0f ca 08
ed 7d bb 6f 45 e5 c4 33 ad 3a 1b 7a 7b ea a1 b2
47 8d f8 0c 6d ef a           ← body 48 字节，加密
```

body 首 dword = `0xf263ccc4`（密文）。**已用固定密钥解开**（第 34 轮）：

```
key  = b"7:;:78675;51;385"          （ASCII，16 字节，AES-128-ECB 无 IV 无填充）
body = 48 字节，正好 3 个块
明文 = 01 00 00 00 31 01 00 00 00 31 00 08 00 00 00 f2 03 22 cf
       10 4e 91 d0 22 67 32 01 68 a4 ff 02 02 00 00 ac 1d f0 01
       00 00 00 00 00 00 00 00 00 00
```

解出的结构（按 u32 小端读）：

| 偏移 | 值 | 说明 |
|---|---|---|
| 0 | `1` | 第一个字段 |
| 4 | `305` (0x131) | 按官方 handler 的读法这是**令牌长度** |
| 8 起 | 高熵 28 字节 | 被当作令牌内容 |

> 这解释了官方为什么在令牌处就失败：handler 读 `len = 305`，
> 但整个 body 只有 48 字节，`get_str(token, 0x801, 305)` 必然读不够 → 直接 return。

**交叉验证**：这段明文与 70S2A3 交付包记录的
`010000003101000000310008000000f2...` **逐字节一致**，
独立确认了密钥正确、抓包为真实 5.382 登录包。

#### 服务端反应

`df_game_r` 日志：

```
[10:04:35] send_packet(687): SEND ERROR DISCONNNECT NOW FD[256] : 32(Broken pipe)  ×4
```

**服务端拒绝该登录包并断开**——与 §12.1 的判断一致：5.382 发的是
`type=1 + 账号`，pack2 要 `patch_time + RSA token`。

#### 状态与后续

- `nengine.dll` **仍未加载**（`tasklist /m` 确认），客户端没到"进世界"阶段；
- 客户端画面停在频道选择，需输入驱动。**输入注入要点**（实测）：
  窗口在 `(0,0) 640×480`；游戏内绘制光标 ≈ OS 坐标 × 1.36；
  必须先 `SetForegroundWindow` 再 `SendInput`，纯 `PostMessage` 无效；
- 下一步就是 §12.1 里的"协议翻译代理"：把客户端这条 48 字节登录包
  换成带 RSA token 的 pack2 登录，再把服务端应答翻回客户端格式。

### 12.3 尝试用真实流量验证：第 17 轮的失败记录

原计划：在 `127.0.0.1:7005` 起裸 TCP 监听，启动客户端，抓它真实发出的帧，
再用本项目的 `dnf/protocol.py` 验证头格式 / 校验和 / AES 解密。

实测结果：

```
listener: [('listening', 7005)]
client pid 2280
captured data chunks: 0  total 0 bytes
```

**客户端 20 秒内从未连接到 7005**（连 `accept` 都没触发）。
与 §5 的发现一致：客户端在登录之前就停住了（`nengine.dll` 都没加载），
网络栈根本没走到。

因此本文档里的协议结论**仍来自用户侧的研究与静态反汇编**，
没有在本环境里用真实流量复核过。要做这件事，必须先让客户端进入登录阶段——
而 §12.1 说明这条链是通的，只是本环境还没跑起来。

---

## 7 个未实现密码器：在服务端已全部定位（第 43 轮）

之前只知道"14 图里 7 个没实现"。在官方服务端 ELF（未 strip）里，
**这 7 个都是完整的 `CNCrypto*` 类**，带 `Initialize` / `Encrypt` / `Decrypt` /
`GetKeySize` / `GetBlockSize` / `SetMode`。

| 类 | 构造函数地址 | 构造大小 |
|---|---|---|
| `CNCryptoTwoFish` | `0x0809D328` | 157 B |
| `CNCryptoKasumi` | `0x0809A4B0` | 157 B |
| `CNCryptoKhazad` | `0x0809AA54` | 157 B |
| `CNCryptoSkipjack` | `0x0809C8AC` | 157 B |
| `CNCryptoMulti2` | `0x0809AFF8` | 157 B |
| `CNCryptoAnubis` | `0x08099264` | 157 B |
| `CNCryptoNoekeon` | `0x0809B59C` | 157 B |

服务端共 **224 个 `CNCrypto*` 符号**（还有 BlowFish、Cast5 等），是一套完整密码库。

### 7.1 已确认是**标准实现**的两个

在 `.rodata` 里直接搜到了标准 S-box，**逐字节匹配**：

| 表 | 地址 | 前 16 字节 | 标准值 |
|---|---|---|---|
| Twofish q0 | `0x08B23420` | `a9 67 b3 e8 04 fd a3 76 …` | ✅ |
| Twofish q1 | `0x08B23520` | `75 f3 c6 f4 db 7b fb c8 …` | ✅ |
| Skipjack F  | `0x08B23200` | `a3 d7 09 83 f8 48 f6 f4 …` | ✅ |

三张表已导出：`out/server_cipher_tables.json`。

**含义**：Twofish 与 Skipjack 可以直接用公开规范实现，不必逆向。

### 7.2 剩下 5 个的结构

`Encrypt` 全是 **215 字节的同一个包装器**：校验 → 通过 vtable 取块大小 → 按块循环
调用虚函数。真正的块函数在各自 vtable 里，所以查表要再走一层。

### 7.3 下一步

1. 走 vtable 拿 5 个类的真正块函数；
2. 或按 7.1 的办法对它们做 S-box 特征搜索（Kasumi/Multi2/Anubis/Noekeon 的
   首字节签名需先确认，我这一轮用的签名没命中）。

---

## 未实现的高频 opcode：421 / 423 的真实结构（第 48 轮）

服务端日志同时记录加密帧（FRAME）和解密后包体（PLAIN），因此可以直接做字段统计。
一次真实会话中客户端发来 20 种 opcode，服务端未实现 8 种，其中 `421`(36 次)、
`423`(27 次)、`420`(4 次)。

> **更正**：上一轮我推测 421/423 是"位置/移动同步"。**这个推断是错的。**

### 421：周期状态包 + 计数序列（不是移动）

主导形态（27/36 条，长度 48）：

```
20 00 00 00 | 00 | 1b 00 | 1c 00 | 00 00 | 03 00 00 00 | 00 00 00 00 | 01 00 00 00 | ...
   u32         u8    u16     u16     u16      u32 计数器
```

计数器连续递增：`03, 04, 06, 07, 08, 09, 0a, 0b, 0c, 0d`——**周期心跳**特征。

同 opcode 下还有子类型，其中一条携带 ASCII：

```
2e 00 00 00 00 | 34 00 | 02 00 | 65 00 | 26 00 | 24 | "[ANT] 1, 1001, 224415308, 22441538"
                                                      36 = 字符串长度
```

即 421 是**多子类型容器**，既发心跳也发 `[ANT]` 文本（疑似反外挂上报通道）。

### 423：固定 96 字节容器，内含变长密文

27 条样本**全部 96 字节**，头部结构稳定：

```
u32 X      (124 / 136 / 168 / 200，变)
u8  0
u16 X      (与 offset 0 同值)
u16 0x12   (恒 18)
u8  0
u16 X-5    (恒等于 X-5)
u16 0x10   (恒 16)
[82 字节高熵数据]
```

`X` 以 u32 / u16 / u16-5 三种形式重复出现，而外层长度恒为 96 →
说明 **X 是内层载荷长度**，尾部 82 字节是**加密或压缩后的内层数据**。

### 结论

| opcode | 判断 | 依据 |
|---|---|---|
| 420 | 请求类，16 字节，仅 offset 4 在 0/2 间切换 | 4 条样本 |
| 421 | **周期心跳 + `[ANT]` 文本上报** | 计数器递增、ASCII 串 |
| 423 | **变长内层载荷的加密容器** | 固定 96 字节 + 重复长度字段 + 高熵尾 |

**"多人位置同步"不在 420/421/423 里**——它可能就在 423 的内层密文中，
也可能是另一个尚未出现的 opcode（当前会话只有 20 种）。

### 下一步

1. 423 的内层：需要先确认 X 与内层明文长度的关系，再判断加密方式
2. 421 的 `[ANT]` 文本：疑似反外挂上报，可作为 Sanicova 握手的线索
3. 要定位"移动同步"，需要在**有第二个角色可见**的会话里抓包对比

---

## opcode 37 = 位置上报（双窗口实测，第 49 轮）

用"静止 20 秒 vs 走动 20 秒"两窗口对比服务端日志，确定性地定位了位置包。

### 包体结构（明文 16 字节）

```
offset 0  u16  X
offset 2  u16  Y
offset 4  u8   方向
offset 5  u8   恒 100（语义未知）
offset 6..15   全 0
```

### 实测证据

移动窗口里 X 呈等差递减，步长恒定：

```
3675 → 3451 → 3227 → 3003 → 2780 → 2556 → 2332 → 2109 → 1885   (每步 ±224)
```

转向后变为递增：`22 → 245 → 461 → 671 → 810`。

频率：静止 14 次/20 秒，移动 20 次/20 秒——**约 1 Hz 周期上报，与是否移动无关**。

### 与既有服务端实现一致

`server/dnf/game.py:1887 _handle_report_position` 的解析：

```python
x = struct.unpack_from('<H', plain, 0)[0]
y = struct.unpack_from('<H', plain, 2)[0]
direction = plain[4] & 0xFF
```

**逐字节吻合**。所以位置同步早已实现且工作正常。

### 更正两处此前的错误判断

| 此前说法 | 实际 |
|---|---|
| "421/423 是位置/移动同步" | ❌ 421 是周期心跳 + `[ANT]` 文本；423 是变长内层载荷的加密容器 |
| "服务端缺移动同步，只能单机" | ❌ 位置包是 opcode 37，服务端已实现并正确解析 |

真正无法验证的只剩"**多人互相可见**"——那需要第二个客户端，
不是协议缺字段，是**没有第二个玩家**。

### 复现方法

```
tools/move_probe.py --log <server.log> --idle 20 --move 20
```

按提示：前 20 秒不动，后 20 秒持续走动。工具对比两窗口的 opcode 频率与包长。
