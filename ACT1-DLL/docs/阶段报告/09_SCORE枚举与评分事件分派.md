# 09 — SCORE_* 枚举与评分事件分派（老版本 LMA1S-release 客户端）

> 逆向对象：`DNF_OLD_master.i64`（x86 PE32，imagebase=0x401000，LMA1S-release 老版本）
> 分析方法：字符串 xref 检查 → 全段指针扫描 → 数据表分组 → 立即数扫描 → 逆调用链反编译（5 轮 idat 批处理，脚本 `work\sa_score*.py`）
> 原始数据：`数据分析结果\sa_score_result.txt` ~ `sa_score5_result.txt`
> 状态标注：【已证实】= 反编译/数据直读实证；【推断】= 逻辑推导；【待验证】= 需实机/进一步分析

---

## 一、结论先行（TL;DR）

1. **SCORE_* 12 个字符串本身无任何代码引用（xrefs=0 属实），但存在一张 12 项字符串指针表 `0x00B0EA20`**，全代码段扫描确认**没有任何指令引用这张表**（既无表基址立即数、也无表项立即数）——它是**编译后死数据（仅源码枚举名映射，供调试/日志）**。
2. **枚举序号（【推断，高置信】）**：字符串在内存按声明顺序连续排列（0x9A05A4 起递增），即 **HEAL=0, DEBUFF=1, BUFF=2, DAMAGE=3, KO=4, ATTACKED=5, BACKATTACK=6, COUNTER=7, OVERKILL=8, AERIAL=9, UNIONHIT=10, COMBO=11**。而指针表 0xB0EA20 恰好是**逆序镜像**（[0]=COMBO … [11]=HEAL）。运行期代码**不使用**这 12 个枚举数值，实际事件分派走**另一套 1~7 播报事件编号 + 0~5 类目编号**（见下）。
3. **评分事件分派不在单个中心 switch**：老版本的"评分事件"被拆成两个层面——
   - **加分层**：`sub_4D2C50`（唯一加分汇总函数，仅 5 个调用者）按「目标槽×24 + 类目 a3」往评分对象 48 槽表累加；
   - **播报层**：`sub_4E6DA0` 按 a2（1~7）分派事件（2=连击、3=被击、4=finish、5=击杀、6=STYLE、7=TECHNIC），`sub_4E8520` 按 8 个 HK 槽播技巧语音（OVERKILL/BACK_ATK/COUNTER/FINISH/KILL 等）。
   - 这与 1.5 新版（`sub_1E2D840` 中心 switch 0~15）**构成不同**——老版本没有中心 switch，这就是"新老评分系统构成不同"的实证。
4. **评分等级采集锚点**：`dword_B5B410` = 老版**评分对象全局指针**（68 处引用），`+932` = 总评累加值，`sub_4D2410` 按阈值表（35/40/45/55/70/85/95/105）把总评映射为**百分制评分**（非 1.5 版的等级 0~8/F~SSS）。
5. 邻近发现：**连击奖励**（`sub_4E77C0`，阈值 `dword_9A157C=5`）、**连击等级语音**（1/2/3GOOD，`sub_4E8AB0`）、**结算震动**（`sub_4E3B40` 3000~5600ms 衰减 → `sub_8FDA80(通道1/2, 强度)`，物理输出实体【待验证】）；评分等级文字确认走贴图（全库无 F/E/D/C/B/A/S/SS/SSS 等级文本）。

---

## 二、SCORE_* 枚举序号表

### 2.1 字符串本体（连续声明区 0x9A05A4 ~ 0x9A064C）

| 枚举名（推断值） | 字符串地址 | 长度 | IDA 命名 | xref |
|---|---|---|---|---|
| SCORE_HEAL (0) | 0x009A05A4 | 10 | aScoreHeal | 0 |
| SCORE_DEBUFF (1) | 0x009A05B0 | 12 | aScoreDebuff | 0 |
| SCORE_BUFF (2) | 0x009A05C0 | 10 | aScoreBuff | 0 |
| SCORE_DAMAGE (3) | 0x009A05CC | 12 | aScoreDamage | 0 |
| SCORE_KO (4) | 0x009A05DC | 8 | aScoreKo | 0 |
| SCORE_ATTACKED (5) | 0x009A05E8 | 14 | aScoreAttacked | 0 |
| SCORE_BACKATTACK (6) | 0x009A05F8 | 16 | aScoreBackattac | 0 |
| SCORE_COUNTER (7) | 0x009A060C | 13 | aScoreCounter | 0 |
| SCORE_OVERKILL (8) | 0x009A061C | 14 | aScoreOverkill | 0 |
| SCORE_AERIAL (9) | 0x009A062C | 12 | aScoreAerial | 0 |
| SCORE_UNIONHIT (10) | 0x009A063C | 14 | aScoreUnionhit | 0 |
| SCORE_COMBO (11) | 0x009A064C | 11 | aScoreCombo | 0 |

> 相邻字符串间隔 = 名字长度+NUL（+对齐），确认是**一条声明数组被编译器顺序排放**（与 1.5 版 02 报告的做法一致：声明序≈枚举序）。

### 2.2 指针表 0x00B0EA20（12 项 dword，逆序镜像）

```
[0] 0x00B0EA20 -> 0x009A064C SCORE_COMBO       [1] -> SCORE_UNIONHIT
[2] -> SCORE_AERIAL  [3] -> SCORE_OVERKILL  [4] -> SCORE_COUNTER
[5] -> SCORE_BACKATTACK  [6] -> SCORE_ATTACKED  [7] -> SCORE_KO
[8] -> SCORE_DAMAGE  [9] -> SCORE_BUFF  [10] -> SCORE_DEBUFF  [11] -> SCORE_HEAL
```

- 表位于 `.data` 区（段 0xAFD000-0xD1C000），夹在 RTTI 结构（`??_R0?AVCN*`）与表情 ani 指针表（0xB0EA78 起）之间，周围无相邻结构。
- 全段（含代码段 0x401000-0x998000）字节扫描：**表基址 0xB0EA20 与 12 个表项、12 个字符串地址均无任何指令引用**【已证实】。
- 结论【已证实】：该表在编译后为死数据。老版本源码中它应该是类似 `const char* g_ScoreName[] = {...}` 的调试/日志映射，运行期评分加分**不用枚举数值常量**（加分靠 sub_4D2C50 的类目 a3 与事件函数自身 switch）。

---

## 三、评分核心数据表（已证实）

| 地址 | 内容 | 消费函数 | 语义 |
|---|---|---|---|
| `0x00B5B410` | **评分对象全局指针**（68 引用） | sub_4D2C50/sub_4D2410/sub_4E6540/sub_419420… | 老版评分对象（CScore 类） |
| `0x009A0658..0x9A0670` | float 阈值：35/40/45/55/85/95/105 | **sub_4D2410**（主消费，7/7 项） | 评分档位表（70 档在 flt_99F8D0） |
| `0x009A0674` | 0.3333f (1/3) | sub_4D2500/sub_4D25C0/sub_94B9EA 等 | 连击/倍率系数 |
| `0x0099F8D0` | 70 档阈值 | sub_4D2410 | 评分档位（第 4 档 70） |
| `0x00B6FB30/B6FB48/B6FB90` | `0xFFFFFFFF` 数组（运行时填充） | sub_4D2500 | 连击计数槽（a2 索引） |
| `0x00B6FE34~B6FEFC` | 运行时常量：200/500/200 等 | sub_4E6DA0 | 事件定时器/参数区 |
| `0x009A157C / 0x009A1584` | 5 / 2 | sub_4E77C0 / sub_4E8AB0 | **连击奖励阈值**（STYLE/TECHNIC 计数） |
| `0x009A064C 之后` | HK1/HK2/R_HK* 语音名家族（0x9A15E0~0x9A1750） | sub_4E8520/sub_4E77C0/sub_4E7F40/sub_4E8AB0 | **技巧评价语音资源名** |
| `0x00A7C0DC` | "GAMESCORE_SYNC"（网络协议名） | xrefs=0（协议名表间接引用） | 服务器评分同步包 |

### 评分对象字段（dword_B5B410 → this，【已证实】反编译直读）

| 偏移 | 含义 | 出处 |
|---|---|---|
| +48 + 4*(a3+24*槽) | 48 项评分槽表（每目标 24 项 × 槽） | sub_4D2C50 写 |
| +768/772/776、+780/784/788 | 三组分类累加（分组求和） | sub_4D2C50 汇总读 |
| +792 等 | 单值分类 | 同上 |
| +800~816 | 附加项 | sub_4D2C50 求和 |
| +872/876、+888/892、+904/908、+916/920/924/928 | 带索引引用区（受保护容器，经 sub_418260 读） | sub_4D2C50/sub_4E6540 |
| **+932** | **总评累加值**（sub_4D2410 的分档输入）【已证实】 | sub_4D2410 / sub_4D2C50 尾部 |
| +2384 | 事件类型记录（1/2） | sub_4E6DA0 case1/2 |
| +2252 + v | 8 槽播报标志（每槽 1 字节） | sub_4E8520 / sub_4E5E50 |
| +1740 + 64*i | 8 槽每槽 64 字节区 | sub_4E8520 / sub_4E5E50 |
| +368/+372 | 连击计数槽（STYLE 侧） | sub_4E77C0 / sub_4E8AB0 |
| +664 | 连击奖励分（5*(超限+1)） | sub_4E77C0 |
| +589 | 结算震动定时起点 | sub_4E3B40 |

---

## 四、评分事件分派调用链（已证实，逆调用链反编译）

```
[网络层] sub_419420（152-case 大命令分发器，含 "testman111"/"dnftest248" 测试账号、
         GAMESCORE_SYNC 评分同步包族）——23 处直用评分对象 dword_B5B410
    │
[事件源] 战斗/伤害/击杀事件函数
    │  sub_89C410（击杀：sub_4E6DA0(obj,5,a2) + 8槽遍历 sub_4FC550(0..7)）
    │  sub_4BCA70（场景/finale：sub_4E6DA0(...,4,...) + aRStageFinale 结算）
    │  sub_49EB50 / sub_4D3130（通用加分：目标槽+类目+分数 → sub_4D2C50）
    │  sub_529440（buff/debuff 类事件）
    ▼
[加分层] sub_4D2C50(this, 目标槽, 类目a3, 分数a4)   ← 唯一加分汇总，5 调用者
    │  ├─ 槽表累加 this+4*(a3+24*槽)+48
    │  ├─ 汇总 +768/780/792 三组 → 写 872/888/904 索引区
    │  └─ a3∈0~2 → sub_4E6DA0(事件6 = HK_STYLE 播报)
    │     a3∈3~5 → sub_4E6DA0(事件7 = HK_TECHNIC 播报)
    ▼
[播报层] sub_4E6DA0(this, a2事件, a3值)   ← switch 1~7
    │  case1 初始化(计数 200/500/200, this+2384=1)
    │  case2 连击(→ sub_4E5E50(2)，8槽标志 +2252)
    │  case3 被击(1500ms, this+1000+=a3, 播 aHkAttacked)
    │  case4 finish(→ sub_4E5E50(4))
    │  case5 击杀(8槽遍历、this+2685 标记, → sub_4E5E50(5))
    │  case6 HK_STYLE(this+1072, 1500ms, 播 aHkStyle)
    │  case7 HK_TECHNIC(this+1144, 1500ms, 播 aHkTechnic)
    ▼
[语音分派] sub_4E8520（唯一调用者 sub_4EA370 主循环）
    │  8 槽循环：槽=this+64*i+1740，标志=this[i+2252]
    │  case0 OVERKILL / case1 BACK_ATK / case2 COUNTER /
    │  case4 FINISH_01 / case5 KILL（sub_42E770(-1) 选 HK1 或 HK2 版本）
    │  → dword_B75A14 vtable+228 播报（UI/音效输出对象）
    ▼
[主循环] sub_4EA370（每帧）: sub_4E9120/4E9AF0/4E4A30/4E3D20/4E6140/4E3B40 + sub_4E8520
    │  250ms 定时 → sub_8FDA80(1,100)/(2,100)
    ▼
[评分显示] sub_4E6540（结算窗口：872/880/888/896 经 sub_418260 读取 → _itoa → UI 槽 567/568）
[等级映射] sub_4D2410：this+932 与 105/95/85/70/55/45/40/35 比较 → 返回 105..35；不足 35 → 0
[结算震动] sub_4E3B40：this+589 定时 3000ms(常量强度)/5600ms(衰减 v3=sub_456D30(..,100,..,5600))/结束满幅
           → sub_8FDA80(通道1,强度)/(通道2,强度) → sub_4375D0 写受保护容器字段
           ⚠ 物理输出实体（XInput/屏幕震动/UI 抖动）【待验证】
```

---

## 五、伪代码摘录（已证实）

### 5.1 评分等级映射 sub_4D2410（百分制分档）

```c
int __thiscall sub_4D2410(char *this) {
    v1 = this + 932;                      // 总评累加值
    if ( sub_418260(this + 932) >= flt_9A0670 /*105*/ ) return 105;
    if ( sub_418260(v1)      >= flt_9A066C /*95*/  ) return 95;
    if ( sub_418260(v1)      >= flt_9A0668 /*85*/  ) return 85;
    if ( sub_418260(v1)      >= flt_99F8D0 /*70*/  ) return 70;
    if ( sub_418260(v1)      >= flt_9A0664 /*55*/  ) return 55;
    if ( sub_418260(v1)      >= flt_9A0660 /*45*/  ) return 45;
    if ( sub_418260(v1)      >= flt_9A065C /*40*/  ) return 40;
    if ( sub_418260(v1)      <  flt_9A0658 /*35*/  ) return 0;
    return 35;
}
```

### 5.2 加分/分派 sub_4D2C50（尾部事件分派段）

```c
*(float *)(this + 4 * (a3 + 24 * v6) + 48) += a4;   // 48 槽表累加（a3=类目, v6=目标槽）
sub_4D25C0(this);                                  // 汇总
// ... 分组求和 +768~792 写回 872/888/904 索引区 ...
v19 = 872 + 888 + 904 + 808 + ... ;                // 总评来源
if ( sub_418260(this + 932) < 0.0 ) v19 = 0.0;
// 事件分派：
switch ( a3 ) {
  case 0: case 1: case 2: sub_4E6DA0(目标, 6, 872值); break;   // HK_STYLE
  case 3: case 4: case 5: sub_4E6DA0(目标, 7, 888值); break;   // HK_TECHNIC
}
```

### 5.3 播报事件 sub_4E6DA0（switch a2 摘录）

```c
case 2:  // 连击
  dword_B6FE40=200; dword_B6FE44=500; dword_B6FE48=200; this[2384]=2;
  ... return sub_4E5E50(2);
case 3:  // 被击（HK_ATTACKED）
  sub_405310(this+1004); sub_8F3E80(1500,0);
  *(this+1000) += a3;
  return UI->vtable228(播 aHkAttacked);
case 5:  // 击杀（KILL，8 槽怪物检查）
  ... for (v6=0; v6<8; v6++) { v7=sub_4FC550(v6); ...同槽判定... }
  this[2685] = v14; this[1668]=a3;
  sub_405310(this+1604); sub_8F3E80(1500,0);
  return sub_4E5E50(5);
case 6:  this[1072]=a3; ...1500ms... 播 aHkStyle;
case 7:  this[1144]=a3; ...1500ms... 播 aHkTechnic;
```

### 5.4 HK 8 槽语音分派 sub_4E8520（switch v10 摘录）

```c
v3 = this + 64*v1 + 1740;                    // 8 槽 × 64B
if ( 条件成立 && this[v25+2252] == 1 ) {      // 槽标志
  switch ( v10 /*槽号*/ ) {
    case 0: 播 HK1/HK2_OVERKILL;  break;      // sub_42E770(-1) 选 1/2 版
    case 1: 播 HK1/HK2_BACK_ATK;  break;
    case 2: 播 HK1/HK2_COUNTER;   break;
    case 4: 播 HK1/HK2_FINISH_01; break;
    case 5: 播 R_HK1/R_HK2_KILL;  break;      // 或 ROBOT_SUMMON_MONSTER
  }
  this[v10+2252] = 0;                          // 清标志（上升沿可轮询）
}
```

### 5.5 连击奖励 sub_4E77C0（阈值 dword_9A157C=5）摘录

```c
for ( i = 0; i < 2; ++i ) {
  if ( *(a1+4*i+368) /*连击计数*/ >= 1 ) {
    ...
    if ( *(a1+4*i+368) >= dword_9A157C[i] /*5*/ ) {
      *(a1+4*i+664) = 5 * (计数值 - 5 + 1);   // 连击奖励加分
      sub_405310(...); sub_8F3E80(1500,0);
      UI->vtable228(播 aHkStyle);
      sub_8AA5A0(241/240); sub_4D2B00(计数, 0/2, UI);
    }
    *(a1+4*i+368) = 0;                        // 清零（增量轮询点）
  }
}
```

### 5.6 结算震动 sub_4E3B40（3000~5600ms 衰减）

```c
result = *(this+589);                          // 震动起点（GetTickCount）
if ( result && (now - result) >= 3000 ) {      // 0xBB8
  if ( now-result >= 5596 ) {                  // 0x157C
    if ( now-result >= 5600 ) {                // 0x15E0
      *(this+589) = 0;
      sub_8FDA80(1, 100);                      // 通道1 满幅
      return sub_8FDA80(2, 100);               // 通道2 满幅
    }
    v3 = sub_456D30(*(this+591), 100, now-result, 5600);  // 衰减插值
    sub_8FDA80(1, v3);  return sub_8FDA80(2, v3);
  }
  sub_8FDA80(1, *(this+591));  return sub_8FDA80(2, *(this+591));
}
```

---

## 六、新老版本评分构成差异（本任务核心价值）

| 维度 | 老版本（LMA1S，本分析） | 新版本（1.5，见 02 报告） |
|---|---|---|
| 中心分派 | **无**中心 switch：加分层 sub_4D2C50 + 播报层 sub_4E6DA0 + 语音层 sub_4E8520 三层分离 | sub_1E2D840 中心 switch case 0~15 |
| 事件编号 | 播报 a2=1~7；类目 a3=0~5；HK 槽 0~7 三套并存 | 单一 case 0~15 |
| 评分等级 | **百分制**：总评 +932 → 0/35/40/45/55/70/85/95/105（sub_4D2410） | 等级 0~8 = F~SSS（占比分档 sub_1DD2100） |
| 评分对象指针 | dword_B5B410（68 引用） | dword_4187B54（26 引用） |
| SCORE_* 枚举 | 12 项仅名字映射表（0xB0EA20 死数据），运行期不用 | 未发现对应枚举（被 case 体系取代） |
| 网络同步 | GAMESCORE_SYNC 协议（sub_419420 152-case 分发器） | 未深挖 |
| 自带震动 | sub_8FDA80 双通道输出（3000~5600ms 结算衰减）【物理实体待验证】 | 引擎侧手柄震动（vibration.rs） |

---

## 七、给主库/后续工作的建议

1. **老版评分事件采集点（按优先级）**：
   - ⭐ `sub_4D2C50`（0x4D2C50）：**唯一加分汇总入口**（仅 5 调用者）——hook 或内存轮询 `评分对象+932` 即得"评分增量/总评"，等价 1.5 版 rank_poll；直调签名 `(评分对象, 目标槽, 类目, 分数float)`。
   - ⭐ `sub_4E6DA0`（0x4E6DA0）：播报事件分派入口（a2=1~7）——**连击(2)/被击(3)/击杀(5)/STYLE(6)/TECHNIC(7)** 全在这里，按 a2 分事件采集（对照任务需求"按事件类型触发不同震动"）。
   - `sub_4E8520`（0x4E8520）：8 槽标志 `this+2252+槽` 上升沿 = **击杀类型事件**（OVERKILL/BACK_ATK/COUNTER/FINISH/KILL），零 hook 轮询即可。
   - `sub_4E77C0`（0x4E77C0）：连击计数槽 `this+368/+372`（阈值 5/2）——连击震动触发点。
   - `sub_4E3B40`（0x4E3B40）：**老版自带结算震动**（3000~5600ms），可作参考实现/直接 hook 复用语义。
2. **评分对象**：`dword_B5B410`（0xB5B410）进主库地址表；`sub_418260`（0x418260，1332 引用）= 受保护浮点读取器，读评分字段一律经它。
3. **待验证**：(a) sub_8FDA80 的两个通道输出到哪（XInput?屏幕震动?）——需要实机 hook 观察；(b) SCORE_* 枚举数值（HEAL=0..COMBO=11）没有直接代码佐证，若实机出现"事件类型编号"再做校准；(c) sub_419420 的 152-case 表里对应 GAMESCORE_SYNC 的 case（评分同步落地路径）。
4. **方法论复用**：字符串 xrefs=0 的老版本模式 = **枚举名表死数据 + 数值散落事件函数 + 网络协议名表间接引用**。找"事件类型编号"应搜"switch 内的常量分支 + HK 槽位"，而不是追 SCORE_* 表。

---

## 附：证据文件索引

| 文件 | 内容 |
|---|---|
| `数据分析结果\sa_score_result.txt` | 段布局、12 字符串 xref、全库关键词枚举、**指针表定位 0xB0EA20**、dword 地图（0x9A0500~0x9A06A4） |
| `数据分析结果\sa_score2_result.txt` | 代码段立即数扫描、**float 阈值表消费 sub_4D2410**、HK 串消费 sub_4E8520、网络串 xref |
| `数据分析结果\sa_score3_result.txt` | sub_4D2410 11 调用者、sub_418260 概览、main loop sub_4EA370、sub_4E6DA0、B6FB30 槽区 |
| `数据分析结果\sa_score4_result.txt` | dword_B5B410 68 引用、**加分分派 sub_4D2C50 全文**、sub_8FDA80、兄弟函数反编译 |
| `数据分析结果\sa_score5_result.txt` | sub_4D2C50 5 调用者、击杀事件 sub_89C410、sub_419420 152-case 分发器开端、阈值 5/2 确认 |
| `work\sa_score1~5.py` | 五轮 IDAPython 脚本（可复跑） |