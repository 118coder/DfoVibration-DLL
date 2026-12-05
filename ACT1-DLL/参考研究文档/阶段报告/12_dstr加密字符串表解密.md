# 12_阶段报告：dstr 加密字符串表解密（SA-STR）

> 任务：分析 DNF 老版本（LMA1S-release，x86）"加密字符串表（dstr）"机制，
> 找出 finale1.wav / finale2.wav / sounds/ui / sprite_common_activestatus 的出处。
> 结论先行：**本构建不存在 dstr 加密字符串表；目标路径根本不在 .exe 内**，
> 而是在客户端**外部数据文件**（SoundPacks/*/audio.xml、String.lst、NPK 包索引）中。

---

## 一、结论（已证实）

| # | 结论 | 证据 |
|---|------|------|
| 1 | **无 dstr 加密表**。17 处 "dstr" 明文命中全部是子串误报（`HandStrike→"...ndStrike..."`、`DSTRAIGHT`、`ReadStream→"Rea[dStr]eam"`、`loadstring→"loa[dstr]ing"`） | 见数据文件 §17处命中判定表 |
| 2 | **"0x5FC048 加密区"是文件偏移而非 VA**。文件偏移 0x5FC048 = VA 0x9FC048 = **明文**字符串区（`Effect/Animation/FastShootUp.ani`、`R_GN_FINAL_SHOT`…） | sa_dstr_verify.txt：VA 0x9FC000 区块 hexdump 全 ASCII 明文 |
| 3 | finale1.wav / finale2.wav / sounds/ui / sprite_common_activestatus / sounds_hookup 在 exe **原始字节与 IDA 字符串枚举中均 0 命中**（ASCII 与 UTF-16LE 双查） | PowerShell 全文件扫描（见 sa_dstr_result.txt §扩展名盘点） |
| 4 | 音频走**"声音标签 → 外部 audio.xml"**映射：`SoundPacks/<pack>/audio.xml` + `String.lst` 由 sub_4356D0 初始化加载；标签明文存在（R_STAGE_FINALE / CONDITION_* / SCORE_*） | sub_4356D0 反编译：`_access("SoundPacks/")`、`sub_719B80("String.lst")`、sub_90E680("AudioTagDatabase"/"Music") |
| 5 | **NPK 包按目录 `*.npk` 扫描加载**（sub_8CCC70），故 `sprite_common_activestatus.NPK` 磁盘文件名无需出现于 exe；exe 内只有 NPK 内部路径且为明文（`Common/ActiveStatus/...` 60+ 条） | sub_8CCC70 反编译：`_findfirst("*.npk")` 循环 fopen |

## 二、音效播放链路（已证实）

```
sub_433890(tagName, ...)                      // 音效/事件标签统一入口
  └─ sub_90DF30(this, a2=tagName, ...)        // 声音系统核心
       └─ sub_90DCA0(a2)                      // 按标签查 AudioTagDatabase
            └─ sub_90DE30 / sub_90F570        // 实际播放（wav 路径来自外部映射）
```

- BOSS 终幕音效：字符串 `R_STAGE_FINALE` @ **0x99FBD0**（明文）
  - 唯一 xref：**0x4BCC38 in sub_4BCA70** → `sub_433890(aRStageFinale, -1, 0, 0)`
  - sub_4BCA70 的 3 个调用点：0x674135 / 0x6B1EA4 / 0x6C6CF4（结算阶段相关，IDA 未自动命名）
- 标签表样例（明文，均有 "_LOOP"/"CONDITION_"/"SCORE_" 后缀）：
  `KILL_WAVE_LOOP`@0x9AC5EC、`CONDITION_BLIND`@0x9A0460、`SCORE_KO`@0x9A05DC、`BUFF_SHOWTIME_LOOP`@0x9ABAD8…

## 三、ActiveStatus 体系（已证实，**全明文**，无加密）

- 定义表：`Etc/ActiveStatusTable_ex.etc` @ **0x99B7F4**，加载函数 **sub_72A720**（xref 0x435A24 in sub_4356D0）
- 资源路径：`Common/ActiveStatus/Animation/Freeze*.ani`、`Particle/*.ptl`、`Blind1.img` 等 60+ 条 @ 0x99FE1C 起
- 日志/配置串：`[ACTIVESTATUS_TOLERANCE_ALL]` ~ `[ACTIVESTATUS_TOLERANCE_SLOW]` @ 0x99BB68 起
- 状态触发标签：`CONDITION_*` @ 0x9A03xx–0x9A05xx

## 四、已验证但未采用/未完成的方法（如实汇报）

1. **PowerShell 全文件单字节 XOR 暴力**（finale1.wav / activestatus.NPK / sounds/ui，256 键）：120s 超时，未完成，属于工具性能限制而非证据缺失。
2. **IDA 全字符串枚举过滤**（sound/wav/audio/snd/finale/activestatus/npk/music/bgm…）：无任何加密表结构迹象，无高位字节串、无异常数据区。
3. **.vmp0 / .SCY 段内容检查**：VT 表/跳转指针数据，非字符串（hexdump 佐证）。
4. 结论性反证：字符串区整体为**明文**（.img 163 处、.ani 909 处等），不存在"部分明文混存"的加密区；若存在逐字节 XOR 的完整加密表，其解密函数必有可寻的引用链，而全库无此类函数。

## 五、下一步建议（供后续子代理直接使用）

1. **振动挂钩目标修正**：不依赖解密字符串，直接挂钩音效标签入口
   - 首选：`sub_433890`（读第 1 参数字符串，匹配 `R_STAGE_FINALE` / `CONDITION_*` / `SCORE_*` 触发震动）
   - 次选：`sub_90DF30` / `sub_90DCA0`（更深一层，标签解析后）
   - BOSS 死：sub_4BCA70（R_STAGE_FINALE 播放点）
2. 若确需真实 wav 路径（如做音频→震动映射表）：去客户端安装目录读
   `SoundPacks/<pack>/audio.xml`（外部文件，exe 不含，本机可能无该目录需从镜像获取）
3. ActiveStatus 震动：接 sub_72A720（解析 ActiveStatusTable_ex.etc）或
   `Common/ActiveStatus/*` 资源加载处（状态特效出现时刻）
4. 可复用脚本（均基于副本 sa_dstr.i64，只读主库不受影响）：
   - `IDA分析脚本\12_sa_dstr_recon.py` — 关键字字符串+区域 dump 模板
   - `12_sa_dstr_sound.py` — 音效/状态字符串全量枚举+xref
   - `12_sa_dstr_verify.py` / `12_sa_dstr_final.py` — 反编译模板
   - PowerShell 原始字节扫描逻辑见 `数据分析结果\sa_dstr_result.txt`（可直接改写）

## 六、产出文件

- 原始数据：`E:\LX\DfoVibration_OLD\数据分析结果\sa_dstr_result.txt`
  （另：sa_dstr_recon/sound/verify/final/final2.txt 为各轮中间结果）
- 本报告：`E:\LX\DfoVibration_OLD\docs\阶段报告\12_dstr加密字符串表解密.md`