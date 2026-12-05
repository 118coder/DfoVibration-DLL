# DNF 5.382 独立客户端引擎

不依赖原 `DNF_unpacked.exe` 的自主客户端引擎。C++17 + Direct3D9 + w64devkit（g++）。

## 范围原则（重要，2026-11-14 确立）

> 本工程是**「重构客户端逻辑 + 与真实客户端对比」的工具**，不是要替代真实客户端的成品。
> **只重构「模拟服务端 + 真实客户端已经跑通」的部分**；
> 真实客户端还没跑通的功能（城镇里角色不可见、装备栏格子为空、宠物显示等），
> **不在引擎里自行造实现**——那些要回到真实客户端上去查、去打通，再回头补模拟服务端。

因此引擎的定位是：

1. 把我们从客户端逆出来的**格式/协议**用最小实现验证一遍（做得到 = 理解正确）；
2. 用同一份服务端数据跑一遍，和真实客户端**对比**，差异就是理解错误或服务端缺包的地方；
3. 最终目标仍然是**真实客户端 + 模拟服务端跑通**，引擎只是旁证工具。

**已冻结（真实客户端未跑通，不许在引擎里造）**：城镇纸娃娃渲染、装备栏格子内容、宠物显示、物品图标（依赖 PVF item 数据，真实客户端那边尚未打通）。

### 第二条铁律：每一步必须可追溯到客户端

引擎里任何一段逻辑，都必须能指出它在真实客户端里的**来源**（具体指令地址 / 数据结构 / 数据文件）。
**说不出来源的实现一律不算重构，只能算编**——它既验证不了理解，也搬不回真实客户端，
还会制造"引擎画出来了 → 客户端应该也能画出来"的假对比。

反例（已冻结）：纸娃娃里"挑面积最大的帧""按画布中心对齐"是我自己的规则；
真实客户端用的是 `.ani` 的帧索引、`offX/offY` 与状态机。**两者不是一回事，不能拿来对比。**


## 目录

```
09-客户端引擎\
  src\main.cpp     引擎入口：Win32 窗口 + D3D9 设备 + 渲染循环
  build.bat        构建脚本（调用 C:\Tools\w64devkit）
  build\engine.exe 产物
  build\engine.log 运行日志（适配器/能力/帧率）
```

## 构建 / 运行

```bat
build.bat
build\engine.exe        :: ESC 退出
```

工具链：`C:\Tools\w64devkit`（g++ 16.2.0，自带 `d3d9.h` / `libd3d9.a`，免安装）。
没有该目录时：把 `w64devkit-x64-*.7z.exe` 自解压到 `C:\Tools` 即可（直接运行 SFX 带 `-oC:\Tools -y`）。

## 里程碑

| # | 内容 | 状态 |
|---|---|---|
| **M0** | 窗口 + D3D9 设备 + Present 循环 + 日志 | ✅ **完成**（2026-11-14 14:06，AMD RX 6750 XT，首帧已呈现） |
| **M1** | 资源层：NPK 索引+名字密钥、IMG 解码（1555/4444/8888 + zlib）、纹理上传 | ✅ **完成**（14:13，`base.img` 303 帧 EOF-OK，画出底部 UI 条） |
| **M2** | 渲染层：纹理缓存、合批（TRIANGLELIST）、画布放置、scissor 裁剪、动画播放 | ✅ **完成**（14:39，底部 UI 条 + champkeyfx 9 帧循环，2 次 DrawCall） |
| **M3** | 字体与文本：客户端自带 TTF → stb_truetype 光栅化 → 动态字形图集 → 彩色文本 | ✅ **完成**（14:41，中文/数字/实时 FPS，整屏 3 次 DrawCall） |
| **M4** | UI 框架：控件树、命中测试、悬停/按下状态机、九宫格窗口（windowcommon 帧 0–8） | ✅ **完成**（14:44，面板 + 两个按钮，模拟点击后 `clicks=2`） |
| **M5a** | 网络：Winsock + entrance 全套握手（0x0B/0x0C/0x05/0x06/0x09/0x0A/0x11/0x12/0x01）+ AES-128-ECB + zlib，解析出 game 地址 | ✅ **完成**（14:47，9ms 完成握手，得到 `127.0.0.1:7002` + 32 字节会话密钥） |
| M5b | 游戏服登录：13 字节上行 + AES 包体、15 字节下行 + g7 解码、op1/op4、收 noti13/noti2 | ✅ **完成**（14:49，15 帧，`type0=24 type2=8`，与服务端数据一致） |
| **M6a** | 数据→UI：noti13 变长行（26 字节 + avatar 数组）解析后画进面板 | ✅ **完成**（14:53，24/24 行，游标 627/627 精确落底 EOF） |
| **M5c** | 下行包体分层：**zlib(可选) → g7**；noti2 subtype0/1/2 分类与 subtype0 全字段解析 | ✅ **完成**（15:35，own-char actor=24 name=test01 equips=9，游标 225/225 EOF-OK） |
| M6b | 物品图标（itemId → PVF icon 路径 → NPK 贴图）+ 角色纸娃娃（.act/.ani 驱动） | 待做（纸娃娃仍冻结） |
| M6 | 城镇地图 + 实体 + 移动 + 相机 + 纸娃娃 | 待做 |
| M7 | 面板：装备栏 / 物品栏 / 背包 | 待做 |

## 与现有资料的对应

- 格式：`03-解析文档/formats.md`（NPK/IMG）、`formats/ani.md`（动画）、`pvf-runtime.md`
- 引擎结构：`03-解析文档/engine-model.md`（2145 个导出 / 312 个类 / 27 个接口）
- 协议：`03-解析文档/protocol.md`、`opcodes.md`、`entrance-and-login.md`
- 参考实现（其它版本、带源码）：`Desktop\双端+源码\双端加源码\服务端\server-src`（DF60A4，.NET 8）
---

## 2026-11-14 15:3x：构建修复 + 下行包体分层 + noti2 subtype0 解析

### 1. build.bat 之前是坏的（已修）

多文件拆分（asset/net/net_game/renderer/text/ui）之后 build.bat 仍在只编译 src\main.cpp，
链接必然失败（undefined reference to SpriteRenderer::...）。也就是说 14:56 那个 engine.exe
是临时命令编出来的、**文档里的构建方法编不出来**。修好后：

```
g++.exe -std=c++17 -O2 -Wall -mwindows -o build\engine.exe ^
  src\main.cpp src\asset.cpp src\net.cpp src\net_game.cpp src\renderer.cpp src\text.cpp src\ui.cpp ^
  third_party\tinyaes\aes.c ^
  -Ithird_party\tinyaes -Ithird_party\stb -Ithird_party\zlib-1.3.1 ^
  third_party\zlib-1.3.1\libz.a -ld3d9 -luser32 -lgdi32 -lws2_32 -static -static-libgcc -static-libstdc++
```

两个坑：aes.c 必须**按 C++ 编**（头文件没有 extern "C"，用 gcc 编符号对不上）；net.cpp 需要 -lws2_32。

### 2. 下行包体是两层的（之前只解了一层）

旧代码对每个下行 body 直接做 g7，于是 noti2 打印出 subtype=171。
171 = 0xAB = G7(0x78) —— **0x78 是 zlib 头**，说明大包是 zlib( g7(明文) )：

```
wire --(首字节 0x78? inflate)--> g7(明文) --g7--> 明文
```

noti13 当初能解对，是因为它的包体没走 zlib。修好后实测：

```
noti2 subtype=2 count=20 plain=1288 B wire=323 B     ← 选角列表
noti2 subtype=0 count=1  plain=225 B  wire=98 B      ← 自己
noti2 subtype=1 count=1  plain=212 B  wire=71 B      ← stats
noti2 subtype=0 count=1  plain=225 B  wire=98 B      ← 登录后补发的换装
```

### 3. noti2 subtype0 全字段解析（可追溯）

布局来源三条独立证据：客户端解析器 0x461D4A 起、真实服抓包 bicap4（247B 有公会样本）、
本机服务端实际发出的 225B。字段：

```
u8 subtype | u16 count | 每条：u16 actorId | u32 nameLen | name |
u8x6 flags | u8 equipCount | equipCount x 14B(slot u8, itemId u32, flags u8, avatar u32, enchant u32) |
73B 固定尾 + u32 公会名长度 + 公会名
```

本机实测（build\engine.log）：

```
noti2[0] own-char actor=24 name=test01 equips=9 9:27000 11:10000 12:14000 13:12000
         14:18000 15:16000 16:20001 17:22001 18:24001
noti2[0] cursor=225/225 EOF-OK guild=(none)
```

**三方一致**：引擎解析 = 服务端发出 = 真实客户端内存里那张 8B x 23 装备表
（27000/10000/…/24001，见 装备栏格子_实证定案_20261114.md 第 2.1 节）。
cursor==size 这个 EOF 不变量与 noti13 的 627/627 是同一套判据。

### 4. 边界

这一步只到 **L1 数据等价**（同一份字节解出同一结构）。**没有**因此去碰纸娃娃/装备栏/物品图标——
那些仍按冻结条款，等真实客户端跑通再说。