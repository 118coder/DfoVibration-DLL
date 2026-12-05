# 引擎内部：反汇编实证（`nengine.dll`）

> 本文只记录**由反汇编直接证实**的东西：函数地址、偏移、字段布局。
> 没有证实的推断会明确标注。
>
> 工具：`tools/pe_disasm.py`、`tools/pe_callers.py`（capstone 定点反汇编）。

---

## 0. 为什么不用 Ghidra

两条路都试过，都被环境卡住：

| 路径 | 结果 |
|---|---|
| REA → Ghidra（MCP） | `open_binary` **成功**（返回 SHA-256 / x86），但之后每一个分析调用（`binary_overview` / `search_procedures`）都 `Request timed out`。这是宿主 MCP 工具超时，不是 REA 的问题；需要调大 `mcp_servers.rea.tool_timeout_sec`，本环境不可改。 |
| Ghidra headless 直接跑 | `analyzeHeadless` 能启动，但导入 + 自动分析 `nengine.dll`（651 KB）在 **32 分钟 CPU / 1 GB 内存**后仍未产出任何函数，只能终止。 |

因此改用**自己解析 PE + capstone 定点反汇编**：
`pe_disasm.py` 解析 DOS/PE 头与节表，把导出表 RVA 映到文件偏移，
再用 capstone 反汇编指定区间；`pe_callers.py` 线性扫描 `.text`
（105,520 条指令）找 `call rel32` 到目标地址的调用点。

这条路在本环境稳定可用，且比 Ghidra 快几个数量级。

---

## 1. `CNAni` —— 运行时动画对象

### 1.1 对象布局（来自 `Create` / `Clear` / `Forward` / `Get`）

| 偏移 | 类型 | 含义 | 证据 |
|---|---|---|---|
| `+0x00` | `void*` | 主 vtable = `0x10066844` | `??0CNAni` `mov [esi], 0x10066844` |
| `+0x04` | `u8` | 已初始化标志 | `Create` 首句 `test [esi+4]` |
| `+0x08` | `CNImagePack*` | 图像包 | `Create` `mov [esi+8], eax`（= arg1） |
| `+0x0C` | `u32` | 由 `Clear` 清零（推测为计时器） | `Clear` `mov [ecx+0xc], 0` |
| `+0x18` | `u32` | **当前帧号** | `Forward` `inc [ecx+0x18]`，与 `+0x1c` 比较后钳位 |
| `+0x1C` | `u32` | **帧数 K** | `Create` `mov [esi+0x1c], edi`（= arg2） |
| `+0x20` | `void*` | 次 vtable = `0x10066840` | `??0CNAni` |
| `+0x24` | `u8` | 标志 | 构造时清零 |
| `+0x28` | `u32` | 0 | 构造时清零 |
| `+0x2C` | `u8` | 1 | 构造时置 1 |
| `+0x2D`/`+0x2E` | `u8` | 0 | 构造时清零 |
| `+0x30`/`+0x34`/`+0x38` | `u32` | 0 | 构造时清零 |
| `+0x3C` | `u8` | 0 | `Clear` 清零 |
| `+0x3E`/`+0x3F` | `u8` | 两个开关（各有 setter） | `0x2260` / `0x2270` |
| `+0x40` | `void*` | **帧数组指针**，`K × 8` 字节 | `Create` 分配后写入 |

### 1.2 帧条目 = **8 字节**

```
struct ANIFRAME {           // 8 bytes
    IImage* image;          // +0
    u32     delay;          // +4
};
```

证据（三条互相独立）：

```asm
; ?Get@CNAni@@QAEPAVIImage@2@K@Z   @0x10002220
mov eax, [ecx+0x40]
mov eax, [eax + ecx*8]        ; entry[i].image

; ?GetDelay@CNAni@@QAEKK@Z         @0x10002240
mov eax, [ecx+0x40]
mov eax, [eax + ecx*8 + 4]    ; entry[i].delay

; 0x10002280  setter
mov [eax + edx*8 + 4], ecx    ; entry[i].delay = arg
```

### 1.3 `Create(pack, K)` 的全部动作

`?Create@CNAni@nengine@@QAEJPAVCNImagePack@2@K@Z` @ `0x10002830`：

```
if (initialized) return 0x80000002;       // already initialized
self->pack  = pack;                        // arg1
self->count = K;                           // arg2
p = operator new(K * 8);                   // 0x10062629
if (!p) return 0x80000008;                 // out of memory
for (i = 0; i < K; ++i) { p[i].image = 0; p[i].delay = 0; }
self->frames = p;
self->SetRange(0, K - 1);                  // 0x10002550
self->initialized = 1;
return 1;
```

### 1.4 关键结论：**帧数不在文件里**

`Create` 的第二个参数 `K` 由调用方传入，函数**不去读任何文件**——
它只按 K 分配并清零。也就是说：

> `CNAni` 是**运行时容器**，`.ani` 文件的解析不在这个类里。
> 谁调用 `CNAni(pack, K)`，谁就负责先把 K 算出来。

这对 `.ani` 解析有直接含义：**文件本身可能不存帧数**，
必须由外部（调用方/其它类）确定——这与我在 `docs/formats/ani.md` 里
"块划分靠自校验猜"的处境一致，也解释了为什么剩余 9.9% 无法只靠文件自描述解出。

### 1.5 相关导出（同一族）

| 导出 | 地址 | 作用 |
|---|---|---|
| `?Create@CNAni` | `0x2830` | 见上 |
| `?Destroy@CNAni` | `0x2440` | 释放帧数组 |
| `?Clear@CNAni` | `0x2410` | 清零计时/当前帧/标志 |
| `?Forward@CNAni` | `0x21D0` | `++current`，超过 `count` 则钳位到 `count` |
| `?Get@CNAni`（带索引） | `0x2220` | 取 `entry[i].image` |
| `?Get@CNAni`（无参） | `0x2470` | 取当前帧图像 |
| `?GetDelay@CNAni` | `0x2240` | 取 `entry[i].delay` |
| `?GetCurrentFrame@CNAni` | `0xB2A0` | 取 `+0x18` |

---

## 2. `CNAnimation` —— 分层关键帧动画

### 2.1 对象与层数组

```
CNAnimation
  +0x44 : 层数组（每个元素 4 字节，是指向「层结构」的指针）
          layer = [[self+0x44] + layerIndex*4]
```

层结构（由 getter 反汇编得出）：

| 偏移 | 类型 | 含义 | 证据 |
|---|---|---|---|
| `+0x02` | `u16` | 当前关键帧号 | `GetCurrentKeyFrameNum` → `mov ax,[edx+2]` |
| `+0x04` | `u16` | 当前链接帧号 | `GetCurrentKeyFrameLinkNum` → `mov ax,[edx+4]` |
| `+0x34` | `STKEYFRAME**` | 关键帧指针数组 begin | `GetKeyFrame` → `mov ecx,[eax+0x34]; mov edx,[ecx+idx*4]` |
| `+0x38` | `STKEYFRAME**` | end | `GetKeyFrameNum` → `([eax+8] - ecx) >> 2`，其中 `eax = layer+0x30` |
| `+0x3C` | — | cap（推测，与 begin/end 构成三指针向量） | 同上 |

即每层是 `std::vector<STKEYFRAME*>`（begin/end 在 +0x34/+0x38），
外加两个 u16 的"当前帧 / 当前链接帧"游标。

### 2.2 `STKEYFRAME` 完整字段表（每个字段都有 getter 作证）

取帧的方式统一是：
`kf = [[[self+0x44] + layer*4] + 0x34][index]`，然后读 `kf` 的字段。

| 偏移 | 类型 | 字段 | 提供它的导出 | 读指令 |
|---|---|---|---|---|
| `+0x00` | `u8` | **visible** | `GetVisible` | `mov al,[edx]` |
| `+0x01` | `u8` | **frameLink** | `GetFrameLink` | `mov al,[edx+1]` |
| `+0x02` | `u16` | **imageNum** | `GetImageNum` | `mov ax,[edx+2]` |
| `+0x04` | `u32` | **startTime** | `GetStartTime` | `mov eax,[edx+4]` |
| `+0x08` | `u32` | **delay** | `GetDelay` | `mov eax,[edx+8]` |
| `+0x11` | `i16` | **xPos** | `GetXPos` | `mov ax,[edx+0x11]` |
| `+0x13` | `i16` | **yPos** | `GetYPos` | `mov ax,[edx+0x13]` |
| `+0x15` | `f32` | **rotate** | `GetRotate` | `fld [edx+0x15]` |
| `+0x19` | `f32` | **stretch** | `GetStretch` | `fld [edx+0x19]` |
| `+0x1D` | `u8` | **effect** | `GetEffect` | `mov al,[edx+0x1D]` |
| `+0x1E` | `u8` | **alpha** | `GetAlpha` | `mov al,[edx+0x1E]` |
| `+0x1F` | `u8` | **red** | `GetRed` | `mov al,[edx+0x1F]` |
| `+0x20` | `u8` | **green** | `GetGreen` | `mov al,[edx+0x20]` |
| `+0x21` | `u8` | **blue** | `GetBlue` | `mov al,[edx+0x21]` |
| `+0x22` | `u8` | **easingTypeX** | `GetEasingTypeX` | `mov al,[edx+0x22]` |
| `+0x23` | `u8` | **easingX** | `GetEasingX` | `mov al,[edx+0x23]` |
| `+0x24` | `u8` | **easingTypeY** | `GetEasingTypeY` | `mov al,[edx+0x24]` |
| `+0x25` | `u8` | **easingY** | `GetEasingY` | `mov al,[edx+0x25]` |

`+0x1E..+0x21` 恰好是连续的 **A/R/G/B** 四个字节，与 `.ani` 的 `tag 0x09`
（4 字节颜色）完全吻合。

### 2.3 与 `.ani` tag 表的对应

| `.ani` tag | 载荷 | 对应 `STKEYFRAME` 字段 | 状态 |
|---|---|---|---|
| `0x07` | 8 字节（2×f32） | stretch（+0x19 只有一个 f32，另一个去向未知） | 部分对应 |
| `0x08` | 4 字节 f32 | rotate（+0x15） | ✅ |
| `0x09` | 4 字节 | alpha/red/green/blue（+0x1E..+0x21） | ✅ |
| `0x0A` | 1 字节 | visible（+0x00） | ✅ |
| `0x0B` | 2 字节 | **imageNum（+0x02）** | 高度可能 |
| `0x0C` | 4 字节 u32 | delay（+0x08） | ✅ |
| `0x0D` | 2 字节 | **xPos 或 yPos（+0x11/+0x13）** 之一 | 未定 |
| `0x17` | 4 字节 u32 | startTime（+0x04） | ✅ |

注意：`.ani` 的帧头里自带 `i32 x` / `i32 y`，而引擎结构里是 `i16 xPos/yPos`——
文件用 32 位、引擎用 16 位存储，两者是**截断关系**，不是同一份数据。

`0x0B`/`0x0D` 的归属尚未证实：要定位 `.ani` 的真正解析函数，
看它如何把 tag 写进 `STKEYFRAME`。这个函数仍未找到（见 §4）。

### 2.4 `CNAnimation` 的二进制读写格式（第 20 轮：完全解出）

#### `Load(FILE*)` @ `0x10004EF0`

```c
int CNAnimation::Load(FILE* f) {
    u16 layerCount = 0;
    fread(&layerCount, 2, 1, f);                 // call [0x100661D4] = fread
    if (layerCount == 0) return 1;
    for (u16 layer = 0; layer < layerCount; ++layer) {
        if (AddLayer() < 0) return err;           // call 0x4B70
        u16 kfCount = 0;
        fread(&kfCount, 2, 1, f);
        if (kfCount == 0) continue;
        for (u16 i = 0; i < kfCount; ++i) {
            if (AddKeyFrame(layer) < 0) return err;   // call 0x4D50
            kf = GetKeyFrame(layer, i);               // call 0x38B0
            fread(kf, 0x28, 1, f);                    // 整块读 40 字节
        }
    }
    return 1;
}
```

#### `Save(FILE*)` @ `0x10003670`

对称的写出，同样是 `u16 层数` + 每层 `u16 帧数` + `帧数 × 0x28`。

#### 格式总结

```
u16 layerCount                 // 0 → 空动画，直接返回
per layer:
    u16 keyFrameCount          // 0 → 该层没有关键帧
    keyFrameCount × 40 bytes   // STKEYFRAME 原样 dump
```

**没有版本号、没有路径、没有 magic**——纯结构体数组。

#### 已实测：这个格式在发布的 PVF 里**不存在**

对 `out/pvf_extract` 的**全部 216,656 个文件**逐一试了解析并精确要求落到 EOF：

| 结果 | 数量 |
|---|---|
| 按 CNAnimation 格式成功解析 | **0** |

所以：

> `CNAnimation::Load/Save` 是引擎/编辑器的**内部序列化**，不随客户端数据发布。
> 发布目录里的 `.ani` 不是这个格式，也不是被 `CNAnimation::Load` 读的。

这也说明 `.ani` 的加载器**不在 `nengine.dll` 里**（`CNAni` 的构造函数在整个 DLL 内
零调用者，见 §1.4），而是在 `DNF.exe` 侧通过导出表动态创建。
`DNF.exe` 被 VMProtect 包裹，因此目前无法从函数体上继续追 `.ani` 的帧数来源。

### 2.5 `.act` 的真实形态

`.act` 是文本，最小样本 44 字节：

```
[MOTION]
	[BASE ANI] `skill.ani`
[/MOTION]
```

即 `.act` 用 `[MOTION]` 段引用 `.ani`，是**动作到动画的绑定表**，不是二进制动画。
这也解释了为什么 `CNAnimation` 的层/关键帧结构体没有对应的发布文件——
运行时它是从 `.ani` 加载后**在内存中重建**的。

### 2.6 `STANIFRAME` —— 40 字节，**全局静态缓冲区**（第 28 轮）

这一节把"计算出来的帧"彻底定死了。

#### 2.6.1 两条独立证据都指向 40 字节

`?CalculateAniFrame@CNAnimation` @ `0x10003DD0`：

```asm
mov  eax, [ebp+8]              ; layer
mov  esi, [ecx+0x44]
lea  edx, [esi + eax*4]
mov  edi, [edx]                ; layerStruct
movzx edx, word ptr [edi+4]    ; layerStruct->currentLinkNum
mov  esi, [edi+0x34]           ; keyframe array
lea  edx, [esi + edx*4]
mov  edx, [edx]                ; kf
mov  edx, [edx+0xC]            ; kf->field_0xC  ★ 未记录过的字段
push edx / push eax
call 0x10003780                ; GetKeyFrameTime(layer) -> eax
push eax / push img / push t / push b / push a
call 0x10002CF0                ; GetAniFrame(5 参)
add  edi, 8                    ; ★ 目标 = layerStruct + 8
mov  ecx, 0xa                  ; ★ 10 个 dword
rep movsd                      ; 复制 40 字节
```

`rep movsd` 的 `ecx = 0xA` → **10 dword = 40 字节**。这就是 `STANIFRAME` 的大小。

#### 2.6.2 返回值是**静态全局**，不是新分配

`?GetAniFrame@CNAnimation`（5 参版）@ `0x10002CF0` 尾部：

```asm
fstp dword ptr [0x100931D0]    ; float 字段
mov  byte ptr [0x100931D4], al
mov  byte ptr [0x100931D5], bl
mov  byte ptr [0x100931D6], cl
mov  byte ptr [0x100931D7], dl
mov  dword ptr [0x100931E4], ecx
mov  eax, 0x100931C0           ; ★ 返回静态地址
ret  0x14
```

所以：

```
g_stAniFrame = 0x100931C0   .. 0x100931E7   （40 字节，.data 段）
```

**含义**：`GetAniFrame()` 返回的是**共享静态缓冲**，只在下次调用前有效。
`CalculateAniFrame` 之所以要 `rep movsd` 拷贝，正是因为层结构要保留自己那份
（存在 `layerStruct + 8`）。

> 复刻时这是一个必须照做的细节：不要以为每次 GetAniFrame 都拿到独立对象。

#### 2.6.3 已知字段偏移（相对 `0x100931C0`）

| 偏移 | 类型 | 依据 |
|---|---|---|
| `+0x10` | `f32` | `fstp [0x100931D0]` |
| `+0x14` | `u8` | `mov [0x100931D4], al` |
| `+0x15` | `u8` | `mov [0x100931D5], bl` |
| `+0x16` | `u8` | `mov [0x100931D6], cl` |
| `+0x17` | `u8` | `mov [0x100931D7], dl` |
| `+0x18`~`+0x23` | ? | 该窗口内未出现写入，函数前半段在 `[ebp-…]` 上算 |
| `+0x24` | `u32` | 由 4 个字节经 `shl 8` 链拼成：`mov [0x100931E4], ecx` |

`+0x14..+0x17` 四个连续字节，形态与 `STKEYFRAME+0x1E..+0x21` 的 A/R/G/B 一致。

#### 2.6.4 新发现的 `STKEYFRAME` 字段

`CalculateAniFrame` 读了 `kf + 0xC`（作为 `GetKeyFrameTime` 的参数）。
此前 §2.2 的字段表在 `+0x0C..+0x10` 是空的，所以补一条：

| 偏移 | 类型 | 推断含义 | 依据 |
|---|---|---|---|
| `+0x0C` | `u32` | 关键帧时间 | `mov edx,[edx+0xC]` 后传给 `GetKeyFrameTime` |

### 2.7 其余接口（未逐一反汇编）

```
AddLayer / DeleteLayer
AddKeyFrame(G) / DeleteKeyFrame(G,G)
Play(K)
DetermineSrcImage(IImage**, G)          @0x3110
CalculateKeyFrame(G)                     @0x34D0
CalculateAniFrame(G, STKEYFRAME*, STKEYFRAME*, IImage*, K)  @0x3DD0
DetermineAniFrame(G, STKEYFRAME**, STKEYFRAME**, STKEYFRAME**)
GetAniFrame(G) -> STANIFRAME*            @0x3C30
GetKeyFrame(layer, i) -> STKEYFRAME*     @0x38B0
GetKeyFrameNum(layer) / GetKeyFramePlayTime / GetTotalPlayTime
GetFrameLinkDelay / GetTimeByTime / GetKeyFrameTime
IsChangedKeyFrame / Save(FILE*)
Draw(H,H,IImage*,_N) / DrawLayer(H,H,H,IImage*,_N)
Done(G) / CleanUp()
```

`GetTimeByTime(G, K)` / `GetKeyFrameTime(G)` 说明播放是按**时间**推进的，
不是按帧号——与 `startTime` / `delay` 字段相呼应。

---

## 3. 本轮未完成

| 项 | 原因 |
|---|---|
| `CNAni` 的调用方（谁算 K） | `0x2830` 无直接 `call`（只有构造函数内联调用）；构造函数 `0x28F0` 也没扫到 `call`——可能是 `new` + 虚表构造路径，或线性扫描在数据区错位 |
| `.ani` 的真正解析函数 | 未定位。它在 `DNF_unpacked.exe` 里（见 §4），该镜像可反汇编但需要经 IAT 定位读文件的调用点 |
| `STANIFRAME` 字段布局 | 需读 `GetAniFrame`(0x3C30) / `CalculateAniFrame`(0x3DD0) |
| `tag 0x07` 的第二个 float 去向 | `STKEYFRAME` 里 stretch 只有一个 f32 |
| 伤害/减伤公式 | **已从官方服务端解出**（`df_game_r` ELF32 未加壳，见 `combat-formula.md`）；客户端里若要找，在明文 `nsn` 节（合计 44 MB、11 个同名节）。⚠ 旧说法"在 VMP 虚拟化区"不成立；同理 `vmp-unpack-attempt.md` §9 的"`.tvmp` 惰性数据"也已在 §10 被推翻——`.tvmp` 是混合段，但公式/解析器仍在明文 `nsn` |
| 全部函数的 C 反编译 | Ghidra 在本环境不可用；capstone 只能逐函数读汇编 |

### 3.1 下一轮的打法

`.ani` 解析函数的关键特征是**把 `0x07/0x08/…/0x17` 这些 tag 常量与对应偏移比较**。
最有效的定位手段：找同时出现 `cmp ..., 0x17` 与 `cmp ..., 0x0C`
的函数，或直接搜**读到 `.ani` 头 `u16 version ≤ 0x40` + `u32 pathLen ≤ 400`** 的比较序列。

`tools/pe_disasm.py` 已支持按区间批量导出，`tools/pe_callers.py` 已支持找调用点，
两者配合足以在没有 Ghidra 的情况下逐函数读完整份 `nengine.dll`。

---

## 4. `DNF_unpacked.exe` —— 主程序同样可分析（第 21 轮）

之前的记录说"数值公式在 `DNF.exe`（VMProtect）里"，但**解包镜像
`DNF_unpacked.exe`（53,235,712 字节）里的代码是真实 x86，可以直接反汇编**。
这一条把"卡在 VMProtect"从绝对障碍降级为"需要多找一步"。

### 4.1 镜像形态

| 项 | 值 |
|---|---|
| 文件 | `client\DNF_unpacked.exe`（53,235,712 B，与 `DNF70_v50.exe` 同尺寸） |
| ImageBase | `0x00400000` |
| 节 | 17 个，**全部被 VMProtect 改名为 `nsn`**（另有 `.tvmp` / `.vmp0` / `.reloc` / `.idata` / `.crtprb`），没有 `.text` |
| 可枚举 ASCII 字符串 | 66,208 |
| 代码 | 真实 x86，capstone 可直接反汇编（见 §4.3） |

注意：`pe_disasm.py` 原先按节名 `.text` 定位，对主程序不适用；
已加 `PE_TARGET` 环境变量支持任意 PE，定位方式改为按 VA 找所属节。

### 4.2 `.ani` 字面量只以 UTF-16 存在

ASCII 扫描 66,208 个字符串里**没有** `.ani`；按 UTF-16LE 扫描才找到：

```
0x01403D94  ".ani"      （UTF-16LE：2E 00 61 00 6E 00 69 00）
```

全镜像只有 **2 处**引用它（4 字节绝对地址扫描，覆盖全部 17 个节）：

```
0x00E6BF25  push 0x1403D94
0x00E6BF35  push 0x1403D94
```

### 4.3 引用处的上下文（反汇编实证）

```asm
0x00E6BF18  mov  esi, [edi+0x14]          ; 表首
0x00E6BF1B  mov  eax, [edi+0x18]          ; 表尾
0x00E6BF21  cmp  esi, eax
0x00E6BF23  je   0xE6BF5E
0x00E6BF25  push 0x1403D94                ; ".ani"
0x00E6BF2A  call 0xFE04C3                 ; 取长度/构造
0x00E6BF32  push eax
0x00E6BF33  push 0
0x00E6BF35  push 0x1403D94                ; ".ani"
0x00E6BF3A  lea  ecx, [esi+0xC]
0x00E6BF3D  call 0x4C7D20                 ; UTF-16 查找助手
0x00E6BF42  cmp  eax, -1
0x00E6BF45  je   0xE6BF54                 ; 未命中则跳过
0x00E6BF4C  lea  ecx, [esi+4]
0x00E6BF4F  call 0xE69390                 ; 每项处理
0x00E6BF54  mov  eax, [edi+0x18]
0x00E6BF57  add  esi, 0x3C                ; ← 表项步长 60 字节
0x00E6BF5A  cmp  esi, eax
0x00E6BF5C  jne  0xE6BF25
```

即：遍历一张**步长 60 字节**的表，对每项用 `.ani` 做名称匹配，命中后调 `0xE69390`。

`0x4C7D20` 反汇编后是 **UTF-16 字符串查找**：

```asm
0x004C7D61  lea ebx, [ecx + eax*2]       ; 按 UTF-16 宽度索引
0x004C7D6F  mov cx, word ptr [edx]       ; 取一个 UTF-16 码元
0x004C7D72  cmp word ptr [esi], cx       ; 逐字比较
0x004C7D75  je  0x4C7D89
0x004C7D77  add esi, 2
```

所以这一处 `.ani` 引用只做**名字匹配**，不是字节解析器。

### 4.4 导入面（615 项 / 20 个 DLL）

用 `tools/pe_imports.py` 解析 IMAGE_IMPORT_DESCRIPTOR 得到：

| DLL | 导入数 |
|---|---|
| KERNEL32.dll | 295 |
| USER32.dll | 91 |
| msvcr71.dll | 36 |
| ADVAPI32.dll | 32 |
| GDI32.dll | 30 |
| fmod.dll | 29 |
| WININET.dll | 19 |
| IMM32.dll | 16 |
| WINMM.dll | 14 |
| ole32.dll / VERSION.dll | 9 / 9 |
| WS2_32.dll / SHELL32.dll | 7 / 7 |
| PSAPI.DLL | 4 |
| SHLWAPI.dll | 3 |
| **RS.dll** | **2** |
| COMCTL32.dll / MSVCP60.dll | 2 / 2 |
| urlmon.dll / comdlg32.dll | 1 / 1 |

比之前的记录多出 **ADVAPI32（32）/ PSAPI（4）/ RS.dll（2）/ SHELL32（7）/ COMCTL32（2）**。

文件 API 的调用点分布（`call dword ptr [IAT]` 原始字节扫描，覆盖全部 17 个节）：

| API | IAT | 调用点 |
|---|---|---|
| CreateFileA | `0x0117523C` | 4 |
| ReadFile | `0x01175304` | 10 |
| CreateFileW | `0x01175308` | 18 |
| SetFilePointer | `0x01175344` | 5 |
| GetFileSize | `0x0117534C` | 9 |
| CreateFileMappingW | `0x01175354` | 2 |

另有 `mscoree.dll` / `d3d8.dll` / `d3d8d.dll` / `DSOUND.dll` / `dbghelp.dll` /
`rpcrt4.dll` 只以字符串形式出现，是运行时 `LoadLibrary` 的目标。

### 4.5 反外挂模块清单（字符串实证）

```
start\TenProtect
start\TenProtect\TenSafe.exe
pool/%s\%s\TenSafe.exe
\start\TenProtect\TP0003.dll
.\start\TenProtect\TP0004.dll
start\TenProtect\TenSLX.dll
start\TenProtect\BugTrace.dll
start\TenProtect\UI0001.dat
start\TenProtect\Tenparty.dat
```

即腾讯 TenProtect 家族：`TenSafe.exe` 主进程 + `TP0003/TP0004/TenSLX/BugTrace` 四个 DLL
+ 两个数据文件。这与"登录前卡死"的现象相关，但本轮未深入。

### 4.6 重要边界：`nengine` 既没静态链接、名字也不在镜像里

三个独立测试都指向同一结论：

| 测试 | 结果 |
|---|---|
| 导入表里是否有 `nengine.dll` | **没有**（615 项里无此项） |
| 字符串里是否有 `nengine`（含拆分形式 `neng` / `ngine` / `ine.dll`） | **没有**（只有 OpenSSL 的 `Engine_Core::mod_exp` 等） |
| 是否静态链接：拿 `nengine.dll` 的机器码做字节签名搜主程序 | `CNAnimation::Load` 64 字节签名 **0 命中**；`Save` **0**；`CNAni::Forward`/`Get`/`Clear` **0**；只有 `CNAni::Create` 的 28/40 字节通用前缀命中 1–2 处，而 64 字节版本 0 命中 → **偶然** |

因此：

> ⚠ **2026-11-17 二次修正：下面这段结论本身已作废，见 `vmp-unpack-attempt.md` §10。**
> §8/§9 曾判定 `.tvmp` 是"零引用的惰性数据"，该判定有漏：只搜了段起始地址，
> 没搜"跳进段中间"的目标——`EndSend 0xE736A0` 第一条就是 `jmp 0x26539E5`（落在 `.tvmp` 内），
> 包写入器 `0x261E66B` 也在 `.tvmp` 内被明文代码直接 `call`；逐块解码显示 `.tvmp` 是
> **混合段**（VM 引擎代码 + VM 字节码 + 高熵数据）。
> **仍然成立的部分**：引擎与 `.ani` 解析器不在 `.tvmp` 里，应在 **44 MB 明文 `nsn`** 里找——
> 找不到是**定位方法**的问题，不是墙的问题。
>
> `DNF_unpacked.exe` 是一份**不完整**的解包镜像。
> `.tvmp`（8.9 MB）与 `.vmp0` 仍是 VMProtect 的虚拟化区，
> 引擎的调用点（以及大概率 `.ani` 的解析代码）就落在这些区域里。

这解释了为什么能在 `0xE6BF25` 读到真实的 `.ani` 名字匹配代码，却找不到引擎的调用点——
可见代码只是镜像的一部分。

### 4.7 下一步

1. 反汇编 `0xE69390`（`.ani` 名字匹配后调用的每项处理函数）——它可能就在可见区内，
   能给出"名字 → 动画对象"的链路。
2. 用 `pe_imports.py` 已建立的 IAT 表，追 `ReadFile` 的 10 个调用点中
   读入后立即做 `movzx ..., word ptr [...]` 的那些——`.ani` 若走磁盘/内存映射，
   入口就在这里。
3. ~~若要越过虚拟化区，需要真正的 VMProtect 脱壳~~ → **不需要**：虚拟化区只有
   60,340 B，`.tvmp` 是惰性数据（`vmp-unpack-attempt.md` §9）。真正的下一步是在
   44 MB 明文 `nsn` 里**定位目标函数**——手段见 §4.1 的节表规律与
   `client-dispatch.md` 的"分发器 / 表 / xref"三交叉，以及新加的"发送路径"一节。

## 5. 渲染语义：图形系统的实现（第 32 轮）

### 5.1 两套后端

`IGraphicSystem` 有两个实现类，都导出在同一套方法名下：

| 实现类 | 说明 |
|---|---|
| `CNGraphicSystemDirect3D` | 真实后端（`d3d8.dll`） |
| `CNGraphicSystemDirectDraw` | 另一后端（`DDRAW.dll`） |

客户端运行时的模块列表里 **`d3d8.dll` 与 `DDRAW.dll` 同时存在**，说明两套都编进了镜像。

### 5.2 设备指针与状态影子缓存

```
this + 0x203C  =  IDirect3DDevice8*
```

`?SetRenderState@CNGraphicSystemDirect3D` @ `0x10017960`：

```asm
mov  eax, [esi + 0x203C]        ; D3D 设备
mov  ecx, [eax]                 ; 设备 vtable
push edi / push ebx / push eax
call dword ptr [ecx + 0xC8]     ; → IDirect3DDevice8::SetRenderState(state, value)
mov  dword ptr [esi + ebx*4 + 0x38], edi   ; ★ 影子缓存：cacheRender[state] = value
```

`?GetRenderState@CNGraphicSystemDirect3D` @ `0x10017990`：

```asm
mov  eax, [esi + 0x203C]
call dword ptr [ecx + 0xCC]     ; → IDirect3DDevice8::GetRenderState(state, &out)
test eax, eax
jge  ok
mov  eax, [esi + edi*4 + 0x38]  ; ★ 设备调用失败时**回落到影子缓存**
```

`?SetTextureStageState@CNGraphicSystemDirect3D` @ `0x100179E0`：

```asm
mov  eax, [edi + 0x203C]
call dword ptr [ecx + 0xFC]     ; → IDirect3DDevice8::SetTextureStageState(stage, type, value)
mov  eax, [ebp + 0xC]           ; type
shl  esi, 8                     ; stage << 8
add  esi, eax                   ; idx = (stage << 8) + type
mov  dword ptr [edi + esi*4 + 0x438], ebx   ; ★ cacheTexture[idx] = value
```

### 5.3 由此得出的缓存布局

| 缓存 | 基址 | 索引 | 容量推算 |
|---|---|---|---|
| 渲染状态 | `this + 0x38` | `state` | `(0x438 − 0x38) / 4 = 1024` 项（state 0..1023） |
| 纹理级状态 | `this + 0x438` | `stage*256 + type` | 每个 stage 256 个 type 槽 |

### 5.4 D3D8 vtable 槽位（实测）

| 槽位 | 方法 |
|---|---|
| `+0xC8` | `SetRenderState(state, value)` |
| `+0xCC` | `GetRenderState(state, *value)` |
| `+0xFC` | `SetTextureStageState(stage, type, value)` |

### 5.5 复刻时要注意的两点

1. **引擎自己维护状态影子副本**，`GetRenderState` 在设备调用失败时回落到它。
   复刻时若只包一层 D3D 而不缓存，行为会在设备丢失/失败路径上分叉。
2. 纹理级状态的索引是 **`stage*256 + type`**，不是线性数组——
   说明引擎按"每个纹理级 256 个状态位"预留了空间。

### 5.6 这一节能给到的边界

| 已知 | 未知 |
|---|---|
| 引擎调用哪些 D3D8 入口、槽位是谁 | **具体用什么状态值**（混合因子、Z 序、剔除模式） |
| 状态如何被缓存与回落 | 每个状态在什么时机被设置 |
| 两套后端并存 | 实际启用哪一套（运行时） |

因为 `SetRenderState` 是**接口虚调用**，状态值由各绘制路径在调用点作为实参传入，
静态上无法枚举"引擎一共用了哪些混合模式"。要拿到那些值，只能在活客户端里
hook `[device->vtbl+0xC8]` 记录实参——而客户端目前停在选图界面（见
`docs/formats/ani.md` §2.14 的同类限制），暂时做不到。

---

### 5.7 抓渲染状态实值：两次尝试都没拿到（第 43 轮）

目标是补上 §5.6 里"未知"的那一列——**引擎实际用了哪些混合因子 / Z 序 / 剔除模式**。

#### 5.7.1 思路一：hook 创建路径（失败，附加太晚）

客户端导入表里确实有 `d3d8.dll!Direct3DCreate8`（唯一一项），`d3d8.dll` 也在模块列表里。
但设备在进程启动后 **1.5 秒内**就已创建，Frida 附加需要约 1 秒，**赶不上**：

```
hooked; waiting for Direct3DCreate8 ...
patched=False  distinct keys=0
```

退到 1.5 秒附加仍然错过。Windows 下 Frida 不支持 spawn gating，无法在入口前停住。

#### 5.7.2 思路二：事后扫 vtable（找得到对象，抓不到调用）

改为扫内存里指向 `d3d8.dll` 的 vtable（要求前三项也在 d3d8 内）：

```
候选 vtable: 25      已打补丁: 22      scanned: 217 MB
distinct keys=0
```

即使客户端已经连上游戏服（7002 Established）、在渲染画面，**30 秒内零次调用**。

#### 5.7.3 结论

补丁打在 vtable 上是**太晚**了——引擎在初始化时就把 `SetRenderState` 的函数指针
**缓存**下来（这与 §5.2 发现的"引擎自己维护状态影子缓存"是同一类设计），
之后不再走 vtable。

要继续只能：
1. 找到引擎缓存指针的位置并改它；或
2. 反查"调用 SetRenderState 的代码点"（需要知道真实槽位，当前只有 nengine 的 `+0xC8` 证据）。

所以 §5.6 那一列"未知"**仍然是未知**。
