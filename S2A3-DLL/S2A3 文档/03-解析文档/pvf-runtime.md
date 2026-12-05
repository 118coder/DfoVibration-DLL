# Script.pvf 运行时分析（本轮结果）

这一轮走了两条此前没有的路，都拿到了实打实的进展，也碰到一个明确的墙。
以下每条都是实测数据，命令与产物都留在仓库里。

---

## 1. 关键发现：`DNF_unpacked.exe` 是已脱壳镜像 ✅

`<USERPROFILE>\Desktop\DNF一键包\client\DNF_unpacked.exe`（53,235,712 字节）
是内存 dump 重建的镜像，**可以静态分析**：

| 指标 | 原版 `DNF.exe` | `DNF_unpacked.exe` |
|---|---|---|
| 文件大小 | 28,292,512 | 53,235,712（≈ SizeOfImage） |
| 各节 `vsize/rawsize` | 2.32 / 1.60 / 2.68（压缩） | **全部 1.00**（未压缩） |
| 每 64 KB 函数开场 `55 8B EC` | **0.00** | **191–253** |
| 导入表 | 只有 `Kernel32.dll` | `.idata` 节完整重建 |
| `NeoplePack_Bill` 的代码引用 | 0 | **2**（`0xef95dd` 等） |

Xref 直接印证了从数据反推的结构：

```
00ef95dd  68 c8584201     push 0x14258c8     ; "NeoplePack_Bill"
00ef95e2  e8 69b10e00     call 0xfe4750      ; memcmp
00ef9611  83 c7 08        add  edi, 8        ; 索引记录步进 8 字节
```

脚本层同样定位到了：`!ScriptPacks`（xref `0xa92df2`）、
`SCRIPT FILE LIST LOAD FAIL!`（xref `0xa9119c`）都落在 `0xa9 0xxx–0xa93xxx`
这一个模块里。

---

## 2. PVF 的真实 I/O 布局 ✅

用 Frida 挂 `CreateFileW/ReadFile` 观察启动过程，客户端对 `Script.pvf`
的读取是**完全确定的 4 步**：

| 序号 | 文件偏移 | 长度 | 含义 |
|---|---|---|---|
| 1 | 0 | 4,096 | 头（含 GUID） |
| 2 | 4,096 | **17,285,120** | **索引区，一次读完** |
| 3 | 17,289,216 | 4,096 | 尾部小表 |
| 4 | 17,293,312 | 154,878,488 | **数据区，一次读完** |

合计 172,171,800 = 文件大小。也就是说：**索引与数据各自被整体读入内存**，
解码是按需进行的。

缓冲区实测与磁盘**逐字节一致**（17,285,120 字节，差异 0.0000%）——
说明客户端**不做就地解密**，而是保留密文、按需解到别的缓冲。

---

## 3. 拿到了解密后的脚本正文 ✅

既然解码结果必然落到堆上，就直接从外部扫描进程内存
（`OpenProcess(PROCESS_VM_READ)` + `VirtualQueryEx` + `ReadProcessMemory`，
只读、不注入）。命中 6 个堆，其中一块 10.5 MB 里是：

```
[name] <12::basic_attack_up_name>
[name2] <12::basic_attack_up_name2>
[explain] <12::basic_attack_up_explain>
...
[feature skill index] 165
[type]  `[passive]`
[skill class]  4
[maximum level]  100
[level info] ...
[static data] ...
[icon] `Character/Common/SkillIcon.img` 76
```

**这是货真价实的 DNF 脚本**（含韩文注释、`<12::key>` 字符串表引用）。落盘：

* `out/pvf_plaintext/decoded_scripts.bin` — 6,388,216 字节原始文本
* `out/pvf_plaintext/decoded_scripts_gbk.txt` — GBK 解码版

结构与统计：

| 项 | 值 |
|---|---|
| 连续正文 | 6.39 MB（偏移 0x20 – 0x617A18） |
| 尾部 NUL 空白 | 4.10 MB（预分配未用） |
| 行数 | 118,018 |
| 字符串表引用 `<N::key>` | 89 |
| 出现的段 | `[static data]`、`[level info]`、`[level property]`、`[death tower]`、`[pvp]`、`[item]`、`[package]`、`[creature]` … |

注意：**没有 `#PVF_File` 头**，全文检索为 0 —— 客户端在解析时把文件头去掉了，
所以无法靠这个标记切分文件。

---

## 4. 更正：此前的"解码在 VM 里"是误判 ❗

第一版缺页探针用了 `d.address`，而对访问违例来说它返回的是**出错指令地址**
（所以它恒等于 `pc`），真正的访问地址在 `d.memory`。修正后重测：

```
故障 1  type=access-violation  pc=0x1d0d87c  mem=0xe849058  insn=mov al,[edx+ecx]
故障 2  type=access-violation  pc=0xe76728   mem=0x220      insn=mov eax,[edi+0x220]
```

* 故障 1 的 `mem=0xe849058` 确实**落在被保护页内**（Frida 把 `0xe849fe8` 向下
  页对齐到 `0xe849000`），但第一版代码用未对齐的 `armed.base` 做比较，
  所以标成了 `other` —— 判据错了，不是结论。
* 故障 2 的 `mem=0x220` 是空指针解引用（`edi=0`），与缓冲区无关。

所以：**目前没有任何证据表明 PVF 解码经过虚拟化代码**。上一轮那句
"PVF 的解码恰好走了这条路径" 应当撤回。

进一步核实也没成功：用 Stalker 跟踪"完成索引读取的线程"，
`events.exec` 在 250 ms 窗口内记录到 **0 个基本块** —— 因为该线程在
这个窗口里恰好没干活（后续的文件读取都发生在 unfollow 之后）。
这是一次测量设计失误，不是"没有执行"。

---

## 5. VM 去虚拟化：先判定，再动手

### 5.1 先回答"到底需不需要"

全量 VMProtect 2.x 去虚拟化是研究级工程（数周量级），
但在本目标上可能**根本不必要**：

| 事实 | 含义 |
|---|---|
| 镜像里 `55 8B EC` 函数开场 191–253/KB | 绝大多数函数是**本机代码**，只有被选中的函数被虚拟化 |
| `.tvmp` 仅 8.8 MB（占 53 MB 的 17%） | 虚拟化范围有限 |
| PVF 读取/解码是引擎最热的启动路径 | 通常不会被逐条虚拟化（性能） |
| 上一轮的"证据"已被证伪 | 没有理由先假定它在 VM 里 |

**因此第一步不是"去虚拟化"，而是"确认解码函数是不是本机代码"。**

### 5.2 判定方案（低成本、可判）

1. **精确的缺页探针**：把保护页对齐到 `buffer & ~0xFFF` 后重新匹配，
   并把 `mem` 归一到页内偏移，确认第一次访问索引缓冲的 PC。
2. **定点 Stalker**：不要用固定时间窗，改为
   `Interceptor.attach` 命中的那一刻起 follow，并在
   `unfollow` 前强制 `Stalker.flush()`；若 `onReceive` 仍为 0，
   说明该线程在等待 I/O，应改为在解析线程（而非读取线程）上 follow。
3. **区域分类**：把执行地址按节归类（`.tvmp` vs 普通节）。
   `.tvmp` 占比 < 5% → 解码是**本机**的，直接静态分析即可；
   > 50% → 才需要去虚拟化。

### 5.3 若确实需要去虚拟化，工作分解

| 阶段 | 内容 | 产出 |
|---|---|---|
| A | 定位 VM dispatcher（handler 表 + 分发表 + 上下文结构） | 结构说明 + 布局脚本 |
| B | 枚举 handler 并归类语义（算术/内存/栈/跳转/调用） | handler 语义表 |
| C | 写 VM 字节码反汇编器（opcode → 助记符） | 反汇编器 |
| D | 定位目标函数字节码、单次执行跟踪校验 | 目标函数伪代码 |
| E | 还原 PVF 编解码算法并用 6.39 MB 明文验证 | 算法实现 |

A–C 是通用基础设施（约 2–3 周人工量），D–E 才有 PVF 的具体收益。
在 5.2 判定出"本机代码"的情况下，A–E 可以全部跳过。

### 5.4 另一条更短的路（建议并行推进）

既然已经有 **6.39 MB 明文**，可以做**已知明文攻击**而不碰 VM：

* 把明文按 `#`/`[` 段结构切出候选文件，逐个在数据区搜索
  "某段明文经过简单变换后出现"的偏移；
* 若编解码是"分块 + 固定变换"，块大小/边界会从统计上暴露；
* 若确认每文件独立压缩（无明文泄漏），再回到 5.2/5.3。

这条路完全不需要反汇编，能先回答"编解码到底是加密还是压缩"这个关键问题。

---

## 7. 编解码器：已定位 —— 按 32 位字 `ROL 6` + XOR ✅

### 7.1 判定结果：**不是虚拟化代码**

把缺页探针改成保护缓冲**内部** 1 MB 处的页（先前保护 `buf` 所在页会连带禁掉前一个
分配的尾部，造成假阳性），一次就拿到了干净的命中：

```
armed  tag=index  buf=0xe87bfe8  probe=0xe97b000  probeOff=0xff018
fault  pc=0xe69218  mem=0xe97b000  tag=index  insn: mov edx, dword ptr [ecx]
```

`0xe69218` 是一条普通的本机 `mov`，落在 `nsn` 代码节内。

> **结论：PVF 索引解析与变换都是本机代码，VMProtect 去虚拟化不需要做。**
> 此前"解码在 VM 里"的判断正式作废。

### 7.2 反汇编：算法本身

`0xe691a0` 与 `0xe691e0` 是一对同构函数（加密/解密），核心循环完全一致：

```asm
; ---- 取全局密钥 ----
00e691a3  mov  edx, dword ptr [0x1abb1ac]   ; 全局密钥字
00e691a9  test edx, edx
00e691ab  je   short skip
00e691ad  xor  esi, edx                     ; 有效密钥 = esi ^ [0x1abb1ac]
skip:
00e691af  shr  eax, 2                       ; eax = 长度 / 4
00e691b2  lea  edx, [ecx + eax*4]           ; 结束指针
00e691c0  mov  eax, dword ptr [ecx]         ; 读一个 32 位字
00e691c2  mov  edi, eax
00e691c4  shr  edi, 0x1a
00e691c7  shl  eax, 6
00e691ca  or   edi, eax                     ; edi = ROL32(eax, 6)
00e691cc  xor  edi, esi                     ; ^= 有效密钥
00e691ce  mov  dword ptr [ecx], edi         ; 就地写回
00e691d0  add  ecx, 4
00e691d3  cmp  ecx, edx
00e691d5  jne  0xe691c0
```

即：

```
解密：P = ROL32(C, 6) XOR K
加密：C = ROR32(P XOR K, 6)
K  = (调用方传入的种子) XOR [0x1abb1ac]
```

第二条函数另有 `test byte ptr [ebp+0x10], 3`（长度必须是 4 的倍数）
和 `not esi` —— 说明这对函数接受一个 32 位种子参数，两种方向分别是
`~seed ^ global` 与 `seed ^ global`。

### 7.3 这解释了此前所有的统计异常

| 先前观察 | 用该算法解释 |
|---|---|
| 按字节的周期/相关性全部失败 | 变换作用在 **32 位字**上 |
| 自相关在 lag 4/16 有微弱尖峰 | 4 字节分组边界 |
| 熵 7.25 / 7.95 不降 | `ROL`+`XOR` 是双射，熵不变 |
| 零字节密度仅 0.1% | 同上，零不会被造出来 |
| GBK 双字节密度低于随机 | 字级变换打乱了字节配对 |
| 常见 2/3-gram（`5EAA`、`033353`） | 字内旋转导致的固定位模式 |

### 7.4 还差什么：密钥

`[0x1abb1ac]` 在文件里是 **0**（`.data` 未初始化，运行时才写），
且有效密钥还叠了一个调用参数，所以常量未知。

已验证过：取 `K=0` 或"首字为小整数"的 16 位枚举（65,536 个候选）都
得不到可读明文 —— 符合"真实首字 > 0xFFFF"的预期。

拿到密钥有两条确定的路：

1. **运行时读取**（最直接）：Frida 挂 `0xe691e0` / `0xe691a0`，
   记录 `ecx`（种子）、`[ebp+0xc]`（缓冲）、`[ebp+0x10]`（长度），
   再读 `[0x1abb1ac]`；有了 `K` 就能离线解全量。
2. **已知明文反解**：索引解密后是树结构，若首字是节点数/版本号，
   可用明文侧（我们已有 6.39 MB）交叉验证出 `K`。

---

## 8. 编解码器已完全解开 ✅✅

### 8.1 三处判据错误的修正

| 轮次 | 错误 | 修正 |
|---|---|---|
| 第一次 | 用 `d.address` 当访问地址 | 访问地址在 `d.memory` |
| 第二次 | 保护 `buf` 所在页 | `buf` 未页对齐，会连带禁掉前一分配，改保护缓冲**内部** 1 MB 处 |
| 第三次 | 在 `push ebp` 处 hook 却读 `[ebp+0xc]` | 此时 `ebp` 仍是调用者的，栈参在 `esp+8` / `esp+0xc` |

三处修完立刻拿到干净数据：

```
enter  eax=0x8faa5ea7  ecx=0x34e50  buf=0xe74f020  len=17,290,552  global=0
```

`len` 正好等于头里的 `index_size`，说明这就是索引解密调用。

### 8.2 算法

`0xe691e0` 的完整循环：

```asm
loop:
  edx = *p
  edx ^= ebx                 ; ebx = arg_eax ^ [0x1abb1ac]
  eax  = ROR32(edx, 6)       ; (edx>>6) | (edx<<26)
  *p   = eax
  esi  = table[((byte)eax ^ esi) & 0xFF]   ; 滚动状态，只进返回值
  ...
```

关键判定：**滚动状态只汇总进返回值**（函数尾部 `not/sub/neg/sbb/inc` 算出
0/1，与 `[ebp+8]` 比较），**从不回写进被处理的数据**。所以落盘变换就是：

```
解密:  P = ROR32(C ^ K, 6)      按 32 位小端字
加密:  C = ROL32(P, 6) ^ K
K = 0x8FAA5EA7
```

（`[0x1abb1ac]` 与 `0x1abb270` 的表在文件里都是 0，运行时才填；实测
`global = 0`，所以 `K = arg_eax`。`arg_ecx = 0x34e50` 只影响校验和。）

### 8.3 验证：256 字节逐字节命中

从运行中的客户端抓取同一缓冲的进/出快照，套用上式：

```
before: 67 04 b9 8f 67 52 aa 8f ...
after : 6b 4d 00 00 33 00 00 00 65 71 75 69 70 6d 65 6e 74 ...
ROR32(C^K,6) match=True      ← 64 个字全部一致
ROL32(C^K,6) match=False
ROR32(C,6)^K match=False
```

明文是 `equipment/character/common/wrist/brac_2choro994.equ` —— 文件路径。

### 8.4 索引全量解开

| 项 | 值 |
|---|---|
| 头部 | `guid_len=36`、GUID `13ff9a94-…`、**`0x28` entry_count=114,546**、`0x2C` index_size=17,290,552 |
| **`0x30`** | **索引密钥 `0x8FAA5EA7`**（明文存储，不是"未知字段"——第 35 轮确认） |
| **`0x34`** | **真实记录数 `216,656`**（与逐条解析出的条数完全一致） |
| 索引密文起点 | **文件偏移 0x38**；解密后**先有 4 字节前缀**（实测 `19,819`，目录数一类），再进入记录序列 |
| 解密后非零率 | 92.96% |
| 还原出的路径 | **164,757 条唯一路径**（头部 `0x28` 声明的 114,546 与真实条数 216,656 都对不上，`0x34` 才是准的） |

扩展名分布（与 DNF 资源体系完全一致）：

| 扩展名 | 数量 | 含义 |
|---|---|---|
| `.ani` | 73,972 | 动画 |
| `.equ` | 29,862 | 装备 |
| `.act` | 4,772 | 动作 |
| `.stk` | 4,521 | 技能 |
| `.atk` | 2,809 | 攻击 |
| `.obj` | 2,717 | 对象 |
| `.key` | 2,622 | 关键帧 |
| `.qst` | 1,880 | 任务 |
| `.ai` / `.aic` | 1,775 / — | AI |

`dnf/pvf.py` 已实现：`decrypt/encrypt`、头部解析、索引自定位（用解密结果
自校验起点）、路径提取。往返加解密 `encrypt(decrypt(x)) == x` 已验证。

产物：

* `out/pvf_decoded/index_decrypted.bin` — 17,290,552 字节解密索引
* `out/pvf_decoded/paths.txt` — 164,757 条路径

### 8.5 索引记录布局（已解）

**索引解密后的整体形状**（第 35 轮补明，之前这段只写在散文里）：

```
索引 = u32 prefix            ← 实测 19,819（目录数一类），必须跳过
       u32 strlen;  char path[strlen];  u32 size;  u32 key;  u32 offset;  u32 extra
       [重复 216,656 次]
```

记录格式**完全统一**，216,655 次转换之间间隔恒为 16 字节：

```
u32 strlen;  char path[strlen];  u32 size;  u32 key;  u32 offset;  u32 extra
```

字段验证：

| 假设 | 重叠数 | max(offset+size) | 结论 |
|---|---|---|---|
| `offset=f3, size=f1` | **16** / 216,654 | 154,881,192 | ✅ 与 payload 大小完全相等 |
| `offset=f3, size=f4` | 216,654 | 4,447,099,362 | ✗ |
| `offset=f1, size=f4` | 216,654 | 4,294,958,535 | ✗ |

`17,290,608 + 154,881,192 = 172,171,800` —— 正好是文件总长，分毫不差。
索引首部那个 `19,819` 是目录数一类的东西，与 216,655 条记录无关。

### 8.6 payload：每个文件用自己的密钥

payload **不是**用索引的全局密钥，而是**每条记录里的 `key` 字段**：

```
plain = ROR32(cipher ^ record.key, 6)      同样的字变换，只是 K 换成了每文件的 key
```

实测样例（`size / key / offset` 来自索引）：

```
equipment/character/common/wrist/brac_2choro994.equ   key=0x6c1289cf
  -> [name] <3::name_410993>
     [name2] <3::name2_410993>

stackable/cash/package_10ghosthunter_pr2.stk          key=0xed7e1e7b
  -> [name] <13::name_2660069>  [grade] 1  [rarity] 2 ...

quest/pvp/worldwar2.qst                               key=0xb3be52d9
  -> [grade] `[achievement]`  [difficulty] `W`  [gold multiple] 850 ...

aicharacter/_weresist/swordman/gladiator/key/jumpattack.key   key=0xd1a32617
  -> [input] `target opposite direction` 50  [time] 60 ...
```

`f2` 看着像校验和，**实际就是解密密钥**——这一点是整条链上最后一个坑。

### 8.7 全量解包结果

`tools/pvf_extract_all.py` 已把整个 PVF 解到 `out/pvf_extract/`：

| 项 | 值 |
|---|---|
| 文件数 | **216,655** |
| 解出字节 | **154,552,278** |
| 失败 | **0** |
| 耗时 | 213 秒 |

扩展名与目录分布：

| 扩展名 | 数量 | | 顶层目录 | 数量 |
|---|---|---|---|---|
| `.ani` | 122,347 | | `equipment` | 121,365 |
| `.equ` | 44,274 | | `monster` | 32,787 |
| `.act` | 9,794 | | `passiveobject` | 20,725 |
| `.stk` | 7,502 | | `stackable` | 11,338 |
| `.key` | 4,307 | | `map` | 11,153 |
| `.obj` | 4,151 | | `aicharacter` | 6,309 |
| `.ai` | 4,006 | | `character` | 5,335 |
| `.atk` | 3,852 | | `quest` | 3,331 |
| `.qst` | 3,317 | | `skill` | **1,363** |
| `.map` | 2,338 | | `creature` | 1,181 |
| `.skl` | 1,351 | | `common` | 570 |

### 8.8 交叉验证：与运行期内存逐字节一致 ✅

拿第 3 节从活客户端内存里抓的 6.39 MB 明文做比对：

```
match: skill/mage/basicattackup.skl
  file size      3,852
  identical run  3,852 bytes   (100.00% of the file)
  at blob offset 0
```

**完全一致，且正好落在 blob 起始处**——客户端启动时解密出来的第一块脚本就是它。
算法、索引布局、payload 密钥三处全部得到独立验证。

---

## 9. 写入能力：PVF 可回写 ✅

### 9.1 未修改重建 = 逐字节一致

用解出的 216,655 个文件 + 还原的索引重新拼装整个 PVF，与原始文件比对：

```
rebuilt index: 17,290,482  prefix_match=True
re-encrypt check: 216,655 files, 0 mismatches
full rebuild:  172,171,800 bytes  identical=True
sha256 = 959901575acf10d453b297e794edcdaea521e9156765d70eea29e68e1a6520ee
```

**SHA256 与原文件完全相同。** 这是对整个格式模型（头部、索引布局、
每文件密钥、密文边角）最强的一次验证。

细节：索引末尾还有 **70 字节**，是最后一条记录
（`map/gbosstower/animation/buildingbackground_green1.ani`），
它只有 3 个字段（少了 `extra`），所以真实记录数是 **216,656** 而不是 216,655。

payload 里有 164,623 个空隙共 328,914 字节（平均 2 字节），是**对齐填充**，
内容非零（沿用旧数据），重建时按原样保留。

### 9.2 实际修改一个脚本

`Pvf.rebuild(dest, files={path: data})` 支持等长替换。实测把
`skill/mage/basicattackup.skl` 的 `[skill class]  4` 改成 `3`：

```
editing skill/mage/basicattackup.skl: b'[skill class]  4' -> b'[skill class]  3'
  re-read matches edit: True
  diffing every record between original and modded
  total changed files: 1
  archive sizes: 172,171,800 -> 172,171,800
```

只有目标文件变化，其余 216,654 个文件字节不变。

限制：目前只支持**等长**替换（否则要重排 offset，尚未实现）。

---

## 10. 脚本格式解析 ✅

`dnf/script.py` 实现了脚本文本解析器。格式：

```
[section]                  有对应 [/section] 时是块，否则是行内键
[key] v1 v2                行内键值
`quoted string`            反引号字符串
<12::some_key>             字符串表引用
// comment                 注释
[/section]
```

一个坑：`[icon]` 后面没写值、值在下一行，若不用**闭标签前瞻**就会把
后面的 `[static data]` / `[level info]` 全吞进去。解析器已按前瞻修好。

批量解析结果（`tools/pvf_parse_all.py`，**0 错误**）：

| 族 | 文件数 | 解析 | 不同键数 |
|---|---|---|---|
| skills | 1,349 | 1,349 | 57 |
| items | 7,495 | 7,495 | 95 |
| quests | 3,316 | 3,316 | 52 |
| equipment | 40,435 | 40,435 | 203 |
| monsters | 1,354 | 1,354 | 177 |
| maps | 2,337 | 2,337 | 65 |
| dungeons | 139 | 139 | 123 |
| etc/lst | 165 | 165 | 687 |

结构化数据可直接做统计，例如全部 1,349 个技能：

| 维度 | 分布 |
|---|---|
| `[skill class]` | 0:276  1:239  2:271  3:208  4:355 |
| `[maximum level]` | 1:225  5:272  20:222  50:445 … |
| `[level info]` | 首值是**列数**，其后是 `行数 × 列数` 的数值（如 3 列 × 100 行） |

---

## 11. 现状

| 项目 | 状态 |
|---|---|
| PVF 编解码算法 | ✅ 完全还原并逐字节验证 |
| 索引 / records | ✅ 216,656 条，含 offset/size/key |
| 全量解包 | ✅ 216,655 文件 / 154,552,278 字节 / 0 失败 |
| 回写重建 | ✅ 未修改重建 SHA256 一致；等长编辑可用 |
| 脚本解析 | ✅ 56,600 个文件 / 0 错误 |
| 与运行期明文交叉验证 | ✅ 100% 逐字节一致 |

**Script.pvf 全链路（读 / 解 / 改 / 写）已打通，无遗留阻塞。**

工具：

| 名称 | 用途 |
|---|---|
| `dnf/pvf.py` | `decrypt/encrypt`、`records()`、`read_file()`、`rebuild()` |
| `dnf/script.py` | 脚本文本解析器（`Script`） |
| `tools/pvf_extract_all.py` | 全量解包 |
| `tools/pvf_repack_check.py` | 重建一致性校验 |
| `tools/pvf_write_demo.py` | 回写与编辑演示 |
| `tools/pvf_parse_all.py` | 批量解析为 JSON |
| `tools/frida_cipher_spec.py` | 抓密钥/表/快照（解开算法的关键） |
| `tools/frida_faultprobe2.py` | 缺页探针（定位解析代码） |

产物：

| 路径 | 内容 |
|---|---|
| `out/pvf_extract/` | 216,655 个解出的原始文件 |
| `out/pvf_decoded/index_decrypted.bin` | 解密索引 17,290,552 字节 |
| `out/pvf_parsed/*.json` | 56,600 个脚本的结构化数据 |
| `out/Script.rebuilt.pvf` | 未修改重建（与原文件同哈希） |
| `out/Script.modded.pvf` | 修改演示产物 |

后续可做（非阻塞）：

1. **变长编辑**：改动文件大小后重排 offset（含 2 字节对齐规则），即可自由增删内容。
2. 把 `.ani` / `.act` 这些二进制格式也解析出来（动画帧、动作定义）。
3. 用同一套方法处理其他 PVF 变体。
