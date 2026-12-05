# DNF 客户端资源格式（重构规范）

本文档中的全部结构均从 **70S2A3 / 5.382 客户端**（`DNF.exe` 5.3.82.0，Neople/Tencent）的实际数据推导，并在全量数据上验证。标注 ✅ 的结论已在完整数据集上验证；标注 ⚠️ 的为部分验证；标注 ❓ 的为未解决。

---

## 1. NPK 资源包 ✅

客户端共有 **1,184** 个 NPK（`ImagePacks/`、`ImagePacks2/`、`ImagePacks4/`、`SoundPacks/`），
合计 **60,507** 个条目、**49,866** 个唯一虚拟路径。

### 1.1 布局（小端）

| 偏移 | 类型 | 说明 |
|---|---|---|
| 0x00 | `char magic[16]` | `"NeoplePack_Bill\0"` |
| 0x10 | `u32 count` | 条目数 |
| 0x14 | `u32 data_start` | 第一个载荷的**绝对文件偏移** |
| 0x18 | `u32 first_size` | 条目 0 的载荷长度 |
| 0x1C | `Record[count]` | 每条 **264 字节** |
| …  | `u8 trailer[24]` | 固定 24 字节（内容未被客户端使用） |
| data_start | 载荷 | 连续排列 |

不变量（全部 1,184 个文件成立，无一例外）：

```
data_start == 28 + count * 264 + 24
```

### 1.2 索引记录（264 字节）

| 偏移 | 类型 | 说明 |
|---|---|---|
| 0x00 | `char name[256]` | 虚拟路径，**与 256 字节密钥异或**，NUL 结尾 |
| 0x100 | `u32 next_offset` | **下一个**条目载荷的绝对偏移 |
| 0x104 | `u32 next_size` | **下一个**条目载荷长度 |

> ⚠️ 注意前向引用：条目 *i* 的载荷边界来自**记录 i-1**，而条目 0 来自文件头
> (`data_start`, `first_size`)。最后一条记录的 8 字节为无意义残留。

### 1.3 名称密钥 ✅

256 字节，按 `i % 256` 与名字逐字节异或：

```
"puchikon@neople dungeon and fighter " + "DNF" * 73 + "D"
```

要点：与公开流传的 `puchikon@neople dungeonandfighter`（无空格）不同，
**本客户端版本在 `dungeon` 与 `and`、`and` 与 `fighter` 之间各有一个空格**，
构成 36 字节前缀 + 220 字节 `DNF` 重复。

推导方法（可复现，见 `tools/npk_key_final2.py`）：
索引区中大量零填充使密文等于密钥流本身，对 60,495 条记录做"后缀连续性 +
目录前缀字符集"投票即可还原全部 256 字节。

### 1.4 校验结果 ✅

* 全量 60,507 个条目名称解密后 **0 个非法字符**
* 扩展名分布：`54,059 → .img` + `6,448 → .wav`（= 60,507，精确闭合）
* 载荷头部魔数：`Neople Img File\0`、`Neople Image File\0`、`RIFF/WAVEfmt`

### 1.5 引擎侧交叉验证 ✅（第 29 轮）

在 `nengine.dll` 里找到了 NPK 解析器 `0x10037610`，它的读序与本节的模型**完全一致**：

```asm
0x10037651  push 1 / push 0x10 / push &buf / push f ; call fread   ; 读 16 字节
0x10037667  push 0x1006868C                                        ; "NeoplePack_Bill"
0x1003766C  call [0x10066210]                                      ; memcmp
0x10037690  fread(&count, 1, 4, f)                                 ; u32 count
循环 count 次：
0x100376B0  fread(&a, 1, 4, f)
0x100376BB  fread(&b, 1, 4, f)
0x100376C6  fread(name, 1, 0x100, f)                               ; 256 字节名
```

关键点：引擎把头部那两个 u32（`data_start` / `first_size`）当作**「记录 0 的 a/b」**来读，
之后的记录才是 `(off, size, name)`。这正好对应本节 §1.1 的**前向引用**结构——
"条目 i≥1 的载荷边界来自记录 i−1"，两种描述是同一份数据。

数值校验（`sprite_interface.NPK`）：

```
count      = 145
data_start = 28 + 145 × 264 + 24 = 38332
文件里 u32@20 = 38332   ← 完全吻合
```

`nengine.dll` 里并存三种容器魔数，说明它是**多种容器的统一加载器**：

| 魔数 | 位置 | 用途 |
|---|---|---|
| `NeoplePack_Bill` | `0x1006868C` | **NPK 归档**（本节） |
| `Neople Image File` | `0x1006809C` | 单文件图像（`CNImagePack::LoadFile` @0x1D3B0 校验 18 字节） |
| `Neople Sprite File` | `0x1006837C` | 精灵文件 |

主程序里另有 `Neople Img File`。

---

## 2. IMG 精灵容器 ✅

NPK 内的 `.img` 载荷（54,059 个）为精灵图集。

### 2.1 布局

| 偏移 | 类型 | 说明 |
|---|---|---|
| 0x00 | `char magic[16/18]` | `"Neople Img File\0"`（54,035 个）或 `"Neople Image File\0"`（24 个） |
| 0x10 | `u32 table_size` | 记录表**字节长度**（不是 `count*36`，见下） |
| 0x14 | `u32 flag` | 0 或 1 |
| 0x18 | `u32 version` | 本客户端为 2 |
| 0x1C | `u32 count` | 记录条数（含链接记录） |
| 0x20 | `Record[count]` | **变长**，共 `table_size` 字节 |
| 0x20+table_size | 像素块 | 按记录顺序连续排列，每条 `length` 字节 |

> ⚠️ **关键点：记录是变长的。** 若按固定 36 字节遍历，含链接的 `img`
> 会整体错位（本项目最初就踩了这个坑）。

### 2.2 记录两种形态

| 形态 | `type` | 长度 | 字段 |
|---|---|---|---|
| 链接 | `0x11` | **8 字节** | `type`, `target_index` |
| 图像 | `0x0E/0x0F/0x10` | **36 字节** | 见下表 |

图像记录（36 字节）：

| 偏移 | 字段 | 说明 |
|---|---|---|
| 0 | `type` | 像素格式：`0x0E`=ARGB1555(2B/px)、`0x0F`=ARGB4444(2B/px)、`0x10`=ARGB8888(4B/px，字节序 BGRA) |
| 4 | `comp` | `6`=压缩（zlib 或裸 deflate）、`5`=未压缩 |
| 8 | `width` | 像素宽 |
| 12 | `height` | 像素高 |
| 16 | `length` | 载荷字节数 |
| 20 | `x` | 画布内放置 X |
| 24 | `y` | 画布内放置 Y |
| 28 | `canvas_w` | 画布宽 |
| 32 | `canvas_h` | 画布高 |

### 2.3 引擎侧交叉验证 ✅（第 30 轮）

`CNImagePack::LoadFile` @ `0x1001D3B0` 就是 `.img` 载荷的解析器。过掉 18 字节魔数后：

```asm
0x1001D4E5  循环 count 次：
0x1001D4EE    fread(&type, 1, 4, f)              ; u32 type
0x1001D506    cmp eax, 8      → je 0x1D546
0x1001D50B    cmp eax, 0x0E   → je 0x1D546
0x1001D510    cmp eax, 0x0F   → je 0x1D546
0x1001D515    cmp eax, 0x10   → je 0x1D546
0x1001D51A    cmp eax, 0x11   → je 0x1D54B
0x1001D51F    其它 → return 0x8000000C          ; 格式错误
```

- **`0x11` 分支**（0x1D54B）额外 `fread(&index, 1, 4, f)`，再从帧数组里取目标
  → 与本节"链接记录 8 字节 = `type` + `target_index`"一致；
- 其余四种走图像分支；
- 两条分支最后都调 **`[vtable + 0x68]`**，也就是 `IImage::Load(FILE*)`
  （对应导出 `?Load@IImage@nengine@@UAEJPAU_iobuf@@@Z` @ `0x10002CC0`）
  ——**36 字节记录里 `type` 之外的 32 字节由 `IImage::Load` 消费**。

#### 2.3.1 一个补充：引擎接受 `type = 8`，但数据里从未出现

引擎的合法类型集合是 **`{8, 0x0E, 0x0F, 0x10, 0x11}`**，比本节记录的多了 `8`。
而全量统计里 722 万条记录的未知类型数为 **0**，说明这版客户端的数据
**只用 `0x0E/0x0F/0x10/0x11`**，`8` 是引擎支持但未被使用的历史类型。

复刻时若要完全对齐引擎，应把 `8` 也接受进来（行为可参照 `0x0E`）。

### 2.4 像素编码与游标规则 ⚠️（这是本格式最大的坑）

`comp == 6` 时载荷是标准 **zlib** 流（`78 9c` + deflate + 4 字节 adler32），
长度恰好等于记录里的 `length`。

**但 `length` 并不可靠，不能用它推进游标。** 两个实证的坑：

1. **1×1 占位帧**：`comp=5, width=height=1` 的记录声明 `length=4`，
   实际只占 **2 字节**（一个透明 ARGB1555 像素）。每遇到一个这样的帧，
   游标就多前进 2 字节，**误差沿文件累积**。这正是 `sprite/interface/base.img`
   等界面合成图整体错位的根因。
2. **固定窗口截断**：若用固定 64 KB 窗口去探测流，长度 > 64 KB 的载荷
   （如 `pvp_result.img` 里 114 KB 的流）会被截断，解压结果长度不对，
   于是游标再被推错。

正确做法：**相信 deflate 流自己报告的长度**。

```
游标 p 从 data_start 开始；对每条图像记录：
  comp == 6 : 在 p 处 inflate，consumed = len(输入) - len(decompressobj().unused_data)
              窗口至少取 length + 8 KB
              校验：解压长度必须 == w*h*bpp，命中才采用 consumed
              p += consumed            # 而不是 p += length
  comp == 5 : 像素是裸数据，长度恰好 w*h*bpp
              p += w*h*bpp             # 而不是 p += length（占位帧 length 多算 2）
```

**自检不变量**：走完全部记录后，游标必须正好落在文件末尾。
这个不变量把"格式理解是否正确"变成了可判定的问题，见
`tools/img_cursor_check.py`。

### 2.5 覆盖度（全量，2026-11 复核）

对 54,059 个 img（7,222,589 条图像记录 + 554,550 条链接记录）：

| 指标 | 数量 | 占比 |
|---|---|---|
| **游标正好落在 EOF**（文件级） | **54,051 / 54,059** | **99.985%** |
| **像素长度精确匹配** | **7,221,959** | **99.991%** |
| 短于预期（按全透明填充） | 318 | 0.004% |
| 空载荷（占位帧） | 309 | 0.004% |
| 长度超出 | 3 | 0.000% |
| 未知像素类型 | **0** | — |

剩余 8 个文件属 **18 字节长魔数变体**（`Neople Image File\0`）：
其 magic 溢出 16 字节字段，把 `table_size` 的低字节写成 `'e'`，
且表内条数与精灵数不一致（如 `gold_f.img` 是「1 条记录 + 3 个精灵」，
而 `iga_elven.img` 是「4 条记录」）。读取器对此做了两条**自限**处理
（只在该文件主路径无法落到 EOF 时才启用，故对 99.985% 的文件零影响）：

* `table_size != count*36` 或越界时，回退为 `count*36`；
* 用第 2.3 节的 EOF 不变量搜索更短的记录表，取落差最小的布局；
  表中未知类型（`0x00FFFFFF` 填充槽）按"重复上一条"处理。

其中 `iga_elven` 一类已完全正确（4/4 精确、游标恰好 EOF），
`gold_f`/`red_f` 仍有 20–32 字节残差，像素参数尚未完全解出。

---

## 3. Script.pvf ✅（已完全解开，详见 `pvf-runtime.md`）

> **状态更新**：本节早期记录的"主体编码未解"已被后续工作推翻。
> PVF 现在**完全解开**：`plain = ROR32(cipher ^ K, 6)`、索引 K = `0x8FAA5EA7`、
> 每个载荷文件用自己的 key；216,655 个文件全部解出，重建 SHA256 一致。
> 完整记录见 [`pvf-runtime.md`](pvf-runtime.md)。下面保留的是当时的探索过程。

游戏逻辑/数值脚本库，172,171,800 字节。

### 3.1 已确认头部 ✅

| 偏移 | 类型 | 值 |
|---|---|---|
| 0x00 | `u32 guid_len` | 36 |
| 0x04 | `char guid[36]` | `"13ff9a94-0204-0410-845a-ceeffe637190"` |
| 0x28 | `u32 entry_count` | **114,546** |
| 0x2C | `u32 index_size`(候选) | 17,290,552 |
| 0x30 | … | 编码后的主体 |

> 该 GUID 是 PVF 卷标识，属 Neople 资源容器的一贯设计（参见 `nengine.dll`
> 中的 `NeopleFontFile` / `Neople Image File` / `Neople Sprite File` / `NeoplePack_Bill` 魔数族）。

### 3.2 主体编码（历史记录：当时未解，现已解开）

已排除的假设（均有实测依据）：

| 假设 | 结论 |
|---|---|
| 明文脚本 | ✗ 全文无 `#PVF_File` / `[name]` / `.txt` / `dungeon` 等任何明文标记 |
| 复用 NPK 的 `puchikon` 密钥 | ✗ 文件中不存在 `puchikon` / `dungeonandfighter` / `DNFDNF` 任何片段 |
| 绝对偏移的 256 字节周期异或 | ✗ 滞后 256 的自相关 0.0285，与滞后 128/512/1024 的 0.021–0.027 无差异 |
| zlib 压缩流 | ✗ 2,068 处 `78 9C` 候选全部被 inflate 拒绝（"invalid code lengths" 等） |
| 裸 deflate | ✗ 在 0x2C/0x30/0x32/0x34/0x38/0x3C/0x40 及载荷边界 0x107D550 全部失败 |
| 差分/滚动变换 (`c^prev`, `c-prev`) | ✗ 变换后仍为高熵随机，无文本 |
| 简单代换 | ✗ 熵 7.25 与文本熵（≈4.5）不符 |
| **GUID/MD5/SHA1 派生密钥 + 异或/RC4** | ✗ 27 个候选（GUID、无横线 GUID、MD5、SHA1、SHA256、`count`、`index_size`、puchikon 等 × 异或/RC4）全部保持熵 ≥7.1、零密度 ≤0.9% |
| **引擎导出的 `Encrypt`/`Decrypt`** | ✗ 已完整还原算法（见下），但实测套用无效；且其唯一调用点是日志模块 |
| **LZ77（保留 literal）** | ✗ 全文 GBK 双字节密度 0.08122，**低于随机期望 0.08606**；控制字节密度 0.1187；ASCII "单词" 全是随机串（`EwSpF0T`、`kfjfjQi`）。LZ 压缩必然保留大量原文 literal，故排除 |

> 关于 `nengine.dll` 的 `?Decrypt@nengine@@YAXPAXI@Z`（0x10033100）：
> 算法为逐字节双射 `dec(b) = ROL2(b ^ 0x9D)`，5 个 `Encrypt` 调用点
> 全部在 `NiLogger`/`NeopleEngine.LOG` 日志路径上，属**日志混淆**。
> 因其为双射，不改变熵、不增加零字节，与本文件的统计特征无关。详见
> [`engine-api.md`](engine-api.md) §5。

可用的结构线索：

* 熵分区：索引区 ≈ **7.25 bit/B**，载荷区 ≈ **7.95 bit/B**（约 50MB 后跃升）——两者编码方式或内容分布不同
* 字节分布明显偏斜（`0xAA`/`0x03`/`0xD2`/`0x8F`/`0x5E` 各约 1.5%），且 `5EAA`、`AA8F`、`033353`、`AC03` 等 2/3-gram 高频重复 → **密钥流或明文模板存在结构重复**，说明并非强流密码
* 零字节密度仅 0.1%，说明不是"结构化 + 零填充"的朴素异或布局

**结论**：PVF 主体采用自研编码（疑似"分块加密 + 自研 LZ"），需要从
`DNF.exe` 的 VMProtect 虚拟化代码或运行时抓取密钥才能完全解开。

### 3.3 为什么静态分析走到了墙 ✅（已验证）

* **`nengine.dll` 是 NPK 层，不含 PVF 逻辑。** 其导出表里的归档 API 只有
  `Neof_PackFileOpen/Close/LoadAtDir/Clear`；`Neof_PackFileLoadAtDir`（0x10037EC0）
  的行为是：切换目录 → 枚举 `*.npk` → `fopen` → 调用 0x10037610 解析索引。
  这是**明文名 NPK** 的读取器，与本客户端的加密名 NPK 变体都不同。
* **PVF 归 `DNF.exe` 管。** 只有 `DNF.exe` 的明文段里出现
  `DNF_SCRIPT_PACK`、`!ScriptPacks`、`SCRIPT FILE LIST LOAD FAIL!`、
  `Pack::PackSet::get failed. file='%s'`、`Script/Etc/ScreenShotPosInfo.etc`。
* **`DNF.exe` 的代码全部被压缩，无法静态反编译。** 逐节统计
  `55 8B EC` 函数开场密度（每 KB）：nsn0=0.00、nsn1=0.00、nsn2=0.00、
  nsn3=0.00、nsn5=0.00、nsn7=0.00、tvmp=0.00、**vmp0=0.00**、
  nsnB=0.23（唯一含少量代码）。即除一个局部节外，全部是压缩/虚拟化数据。

**因此 PVF 编码的下一步只能靠运行时**：在 `DNF.exe` 解密完成后 dump 内存
（需要 Frida / x64dbg，本机未安装且 craft-anything 声明 `frida` 不可安装），
或对 VMProtect 做去虚拟化。
本仓库的 `dnf/pvf.py` 只暴露已确认的头部事实。

---

## 4. 音频 ✅

`SoundPacks/*.npk` 内为 `.wav`，载荷是标准 RIFF/WAVE（PCM），
可直接用 `Npk.read()` 取出后交给任意播放器。共 6,448 个音效。

`Music/*.ogg` 为独立 Ogg Vorbis 文件（166 个），未加密。

---

## 5. 其它容器

### 5.1 config.vfs ✅

启动器（TenProtect/Tenio）配置容器：

```
0x00  "vfs "
0x08  u32 = 512
0x18  u32 = 3228
0x9C  "daeh"      ← "head" 字节序反转标记
0xA8  u32 = 3
0xAC  zlib 流 ...
```

0xAC 起为若干 zlib 流，解压后依次是 `*.ini` / `*.xml` 文本
（`[outputdump]`、`<?xml ... VersionUpdateData>`、`[FriendlyTips]`、
`<Server>...ver.gamesafe.qq.com` 等）。即启动器把多个 INI/XML 打包进了单文件。

### 5.2 localpackage.lst ⚠️

185,851 字节的签名文件清单：每条含文件名、大小、以及 16 字节摘要，
用于启动器/更新器做完整性校验（结构未完全逆完）。

### 5.3 其它

* `DNF.cfg` — 客户端本地设置（INI，含角色槽位、音量、上次登录日期等）
* `mmog_data.xml` / `mmog_data.tdr` — Tenio 版本与登录配置
* `Tenio*.ini` / `TenioPath.ini` — Tenio 登录模块的 DLL 装载表
* `config/commonconfig.cfg` — 加密配置（非明文）
* `config/*.xml` — 明文：`uiconfig.xml`（渲染后端选择）、`VersionServerConfig.xml`（更新服务器）
