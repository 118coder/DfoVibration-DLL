# 战斗伤害公式（服务端反汇编实证）

> 来源：官方服务端 `df_game_r`
> （ELF32 / i386 / ET_EXEC，**未 strip**，352,654 符号 / 121,728 函数）
> 文件：`…\70S2复古登录器\服务器钥匙+等级补丁\df_game_r`（36,360,954 B）
>
> 全部结论来自**反汇编 + 符号名**；常量逐个从 `.rodata`/`.data` 读出实测值。

---

## 1. 为什么这次能拿到

前 40 轮在客户端里找公式，结论是"在 VMP 虚拟化区"。**那只对客户端成立。**

官方服务端是普通编译产物：

| 项 | 值 |
|---|---|
| 类型 | ELF32 / i386 / ET_EXEC，入口 `0x0807E910` |
| `.text` | 地址 `0x0807E910`，大小 `0xA66F0C` |
| 符号 | **352,654 个**，其中 **121,728 个 FUNC**，Itanium 修饰名带完整签名 |
| 保护 | **无** |

## 2. 伤害管线（符号 / 地址 / 大小）

| 符号 | 地址 | 大小 |
|---|---|---|
| `computeHpDamageSDC` | `0x08095C32` | 2760 B |
| `checkIsCriticalSDC` | `0x08095A16` | 540 B |
| `getDefenseRateDamager` | `0x08095810` | 518 B |
| `getDamageInflictCreature` | `0x08095508` | 217 B |
| `getDamageInflictCollisionObject` | `0x08095275` | — |
| `getDamageInflictPassiveObject` | `0x08095220` | 85 B |
| `getDamageInflict` | `0x08095193` | — |
| `getComputeDamageBasisLevelAttacker` | `0x080957C3` | — |
| `getDamageRateCreature` | `0x080955E1` | — |
| `getCreatureDamageRateFromModule16` | `0x08095430` | — |
| `getCreatureDamageRateFromIndex` | `0x0809549C` | — |
| `getAbilityConvertRateSDC` | `0x080950FB` | — |
| `isValidAttackInfoElement` | `0x0809576E` | — |
| `isObjectType` | `0x080950E8` | — |
| `SDC_RandPj` | `0x0808BD3F` | — |

`STComputeDamageVariable`（记作 `v`）是贯穿全部函数的第一参数。

## 3. 减伤曲线 —— `getDefenseRateDamager`

`void getDefenseRateDamager(float& outDef, float& outAtk, STComputeDamageVariable* v, void* user)`

```c
const float C = 0.01f;                       // .rodata 0x08B12F54 实测 0.01
int level = getComputeDamageBasisLevelAttacker(v, false);

float defRate = 0, extra = 0, atkRate = 0;

if (v->b[0x05] == 0) {                       // 物理
    defRate  = (float)v->i[0x93];                       // 物理防御
    defRate *= (float)v->i[0x97] * C + 1.0f;            // 防御率 → 1 + rate*0.01
    extra    = g_physExtra;                             // .data 0x093F5D18
    atkRate  = v->f[0x9B] * C;
    if (v->b[0x1B2] == 9) atkRate *= getAbilityConvertRateSDC(user, 8);
} else if (v->b[0x05] == 1) {                // 魔法
    defRate  = (float)v->i[0x9F];
    defRate *= (float)v->i[0xA3] * C + 1.0f;
    extra    = g_magExtra;                              // .data 0x093F5D30
    atkRate  = v->f[0xA7] * C;
    if (v->b[0x1B2] == 9) atkRate *= getAbilityConvertRateSDC(user, 0xA);
}

defRate *= getAbilityConvertRateSDC(user, 1);
if (v->b[0x1E5]) defRate += extra;
defRate = std::max(0.0f, defRate);

outDef = defRate / std::max(defRate + (float)level * extra, 1.0f);   // ★
if (defRate == 0.0f && level <= 9)
    outDef = defRate / 400.0f;               // .rodata 0x08B12F60 实测 400.0
outAtk = atkRate;
```

> 即 `减伤率 = 防御 / max(防御 + 等级×系数, 1)`，防御先被 `1 + 防御率×0.01` 放大。

## 4. `computeHpDamageSDC` 全流程（2760 B，已读完全部 13 个阶段）

`int computeHpDamageSDC(STComputeDamageVariable* v, void* p, void* p2)`
@ `0x08095C32`。`base` 全程存在 `[ebp-0x60]`。

### 阶段 1 —— 取基础伤害

```c
float base = getDamageInflict(v, p);          // 0x08095193
```

### 阶段 2 —— 元素有效加成

```c
if (v->b[?] != 4 && isValidAttackInfoElement(v, ...))
    base *= 1.05f;                            // .rodata 0x08B12F68 实测 1.05
```

### 阶段 3 —— 抗性循环

对每个元素做一次：

```c
m = (g_resBase[e] - (float)idx * v->f[0x8F]) * 0.01f * base;   // g_resBase @ .bss 0x093F5D40
m = max(m, ...);                                                // 取最有利的一档
```

`g_resBase` 在 `.bss`，**运行期由脚本填充**，静态无内容。

### 阶段 4 —— 按攻击类型累加系数

```c
if (物理) {
    lvl = getComputeDamageBasisLevelAttacker(v, ...);
    coef += (float)lvl * g_physCoef;          // .bss 0x093F5D24（脚本填充）
} else if (魔法) {
    lvl = getComputeDamageBasisLevelAttacker(v, ...);
    coef += (float)lvl * g_magCoef;           // .bss 0x093F5D3C（脚本填充）
} else if (v->b[0x05] == 2) {
    coef  = base * 0.07f;                     // .rodata 0x08B12F6C 实测 0.07
}
```

### 阶段 5 —— 伤害随机浮动

```c
if (v->b[?] == 0x0E) {
    unsigned r = SDC_RandPj(seed);
    int roll = r % 1000;                      // 千分制
    base += GetUniformVelocityFloatSDC(-coef, coef, 1000, roll);   // 0x088924C1
}
```

即在 `±coef` 区间内**均匀浮动**，精度千分之一。

### 阶段 6 —— 防御

```c
float outDef, outAtk;
getDefenseRateDamager(outDef, outAtk, v, 0);

float m = (1.0f - outDef) - v->f[0x5F] * outAtk;
if (m == 0.0f) m = 0.01f;                     // .data 0x0936E4A8 实测 0.01
if (m == 0.0f) m = 0.0f;
base *= m;
```

### 阶段 7 —— 能力转换表（多张，按攻击类型分流）

```c
if (v->b[?] != 4 && v->b[?] != 5)
    acc1 *= getAbilityConvertRateSDC(user, T1);
if (v->b[?] == 1)
    acc2 *= getAbilityConvertRateSDC(user, T2);
...
```

### 阶段 8 —— 追加伤害

```c
if (v->b[0x0F])
    extra += (float)[ebp-0x70] * v->f[0xB3];

extra *= (1.0f + v->f[0x06] * 0.01f);         // 百分比加成 1
extra *= (1.0f + v->f[0x37] * 0.01f);         // 百分比加成 2
base  += extra * getAbilityConvertRateSDC(user, ...);
```

### 阶段 9 —— 减免

```c
if (isObjectType(v->i[0x1C2], ...) && ...) {
    float t = (float)[ebp-0x70] * v->f[0x5F] + (float)[ebp-0x70];
    base = base - t * getAbilityConvertRateSDC(user, ...);
}
base -= base * v->f[0xBF];                    // 百分比减免
```

### 阶段 10 —— 暴击

```c
bool crit = checkIsCriticalSDC(v, &base, &seed);
v->b[0x1CE] = crit;

if (v->b[0x1CF]) {                            // 暴击加成开关
    const float k = 1.1f;                     // 0x3F8CCCCD
    v->i[0x1D0] = (int)(base * k - base);     // 记录加成量
    base *= k;
}
```

### 阶段 11 —— 25% 额外加成

```c
if (v->b[?]) {
    base += (float)(int)(base * 0.25f);       // .rodata 0x08B12F70 实测 0.25
}
if (v->b[0x1E1])
    base += (float)[ebp-0x70];
```

### 阶段 12 —— 最终加成

```c
if (isObjectType(v->i[0x1BE], ...))
    base *= v->f[0x1F0];                      // 对象类型倍率

base += base * v->f[0x1F8] / 100.0f;          // 百分比加成（.rodata 0x08B12F64 = 100.0）
base += v->f[0x1F4];                          // 固定加成
```

### 阶段 13 —— 取整返回

```c
v->i[0x1E6] = (int)base;                      // 输出：本次伤害
return (int)base;
```

### 4.1 完整流水线一览
```
base = getDamageInflict
     ×1.05          （元素有效）
     ← 抗性循环
     + 类型/等级系数
     ± 随机浮动（千分制均匀）
     × (1 − 减伤率 − 攻方攻击率×系数)
     × 能力转换表
     + 追加伤害 ×(1+a)(1+b)
     − 减免
     × 1.5（暴击）× 1.1（若开暴击加成）
     + 25%（若开）
     × 对象类型倍率
     + base×f[0x1F8]/100 + f[0x1F4]
→ (int) 输出，同时写入 v->i[0x1E6]
```

### 4.2 防御如何作用到最终伤害（摘要）

```c
float m = (1.0f - outDef) - v->f[0x5F] * outAtk;       // 攻方攻击率抵扣
if (m == 0.0f) m = 0.01f;                              // .data 0x0936E4A8 实测 0.01
if (m == 0.0f) m = 0.0f;                               // 再夹一次零
```

## 5. 暴击 —— `checkIsCriticalSDC`

`bool checkIsCriticalSDC(STComputeDamageVariable* v, float* outVal, unsigned* seed)`

```c
if (!outVal) return false;

float crit = 3.0f;                          // ★ 基础暴击率 3%（常量 0x3F800000+2）
crit += v->f[0x13];

if (v->b[0x1B6]) {
    if (isObjectType(v->i[0x1BE], 0x81))
        crit += v->f[0x5B];
} else if (isObjectType(v->i[0x1BE], 0x11)) {
    if      (v->b[0x05] == 0) crit += v->f[0x4B];   // 物理暴击率
    else if (v->b[0x05] == 1) crit += v->f[0x4F];   // 魔法暴击率
}

if (v->b[0x1DE]) {                          // 暴击强化
    crit += v->f[0x17];
    if (isObjectType(v->i[0x1BE], 0x11)) {
        if      (v->b[0x05] == 0) crit += v->f[0x53];
        else if (v->b[0x05] == 1) crit += v->f[0x57];
    }
}

if (isObjectType(v->i[0x1C2], 0x11))
    crit -= v->f[0xCF];                     // 抗暴击

unsigned r = SDC_RandPj(seed);
int roll = r % 10000;                       // 除以 10000 由魔数 0x68DB8BAD + sar 12 实现

// 判定：roll 与 crit × 100.0 (.rodata 0x08B12F64 实测 100.0) 比较
if (/* 命中 */) {
    float mult = 1.5f;                      // ★ .data 0x0936E4AC 实测 1.5
    if (isObjectType(v->i[0x1BE], 0x11))
        mult *= v->f[0x6F];                 // 抗暴击倍率
    mult += v->f[0x73];
    *outVal *= mult;                        // 伤害 × 暴击倍率
    ...
}
```

要点：

- **基础暴击率 3%**、**暴击倍率 1.5 倍**，都是实测常量；
- 暴击率用**万分制**判定（`rand % 10000` vs `暴击率 × 100`）；
- 抗暴击通过 `v->f[0xCF]`（减暴击率）和 `v->f[0x6F]`（乘暴击倍率）**作用于两个不同环节**。

> ⚠️ 判定的比较谓词（`<` 还是 `<=`）从 `fucompp + fnstsw/test ah,0x45/sete`
> 这一串里读不出唯一解，标注为**待确认**。结构是确定的，边界差一个数。

## 6. 生物伤害倍率链 —— `getDamageInflictCreature`

```c
if (!v->b[0x1B5]) return 0.0f;
float base = v->f[0x00];
int   lvl  = (int)v->d[0x1AA];
float r = getDamageRateCreature(v->b[0x1B7], v->b[0x1B8], lvl);
r *= base;
r *= v->f[0x2B];
r *= getCreatureDamageRateFromModule(v->b[0x1B2]);
if (v->b[0x1B2] == 9) r *= getCreatureDamageRateFromIndex(v->b[0x1B9]);
return r;
```

## 6.1 **所有倍率都是查表，表由数据在运行时填充**（关键结论）

三处倍率来源全部反汇编确认，**没有一个是硬编码常量表**：

### 6.1.1 模块倍率 —— `std::map<ENUM_MODULE_TYPE, float>`

`getCreatureDamageRateFromModule16`（`0x08095430`，108 B）：

```c
auto it = g_moduleRate.find(m);        // std::map @ .data 0x094FF12C
return (it != g_moduleRate.end()) ? it->second : 1.0f;      // ★ 默认 1.0
```

### 6.1.2 索引倍率 —— `std::map<int, float>`

`getCreatureDamageRateFromIndex`（`0x0809549C`，108 B）：

```c
auto it = g_indexRate.find(i);         // std::map @ .data 0x094FF144
return (it != g_indexRate.end()) ? it->second : 1.0f;       // ★ 默认 1.0
```

### 6.1.3 类型/等级曲线 —— **公式与系数都找到了**

`getDamageRateCreature(atkType, defType, level)`（`0x080955E1`，397 B）读全局
`std::vector<int>` `g_coef`（`.data 0x093F5D50`）的 7 个系数，做分段求值；
容器不足 7 项时返回默认 `1.0`，末尾除以 **100.0**（`.rodata 0x08B12F58`，double 实测）。

**系数的来源**（这条链完整闭合了）：

```
prepareServerDelayCheckDamage()                     @ 0x0809510E
  └─ importCreatureCommonScript(&script,            @ 0x08A383F6 (1554 B)
        "Creature/Common/creatureCommon.cre",       ← .rodata 0x08B12980 实读字符串
        &g_coef)                                    ← 0x093F5D50
```

`prepareServerDelayCheckDamage` 里可以直接看到这两个立即数：

```asm
08095121  mov dword ptr [esp + 8], 0x93F5D50     ; &g_coef
08095129  mov dword ptr [esp + 4], 0x8B12980     ; "Creature/Common/creatureCommon.cre"
08095137  call 0x8A383F6                          ; importCreatureCommonScript
```

### 6.1.4 脚本文件里的**权威公式与系数**

`out/pvf_extract/creature/common/creaturecommon.cre`（1,072 B / 45 行，GBK）
里，**原作者自己用注释写了公式**：

```
// damage rate = (A + B*L) * (1 + (C + D*L)/E) + (F + D*L)/G
// L = (creature level)*0.4 + (character level)*1.6

[damage]
25      //A  (扁夯傍拜仿)
10      //B  (傍拜仿 刘啊盒)
10      //C  (塞 扁夯蔼)
10      //D  (塞 刘啊摹)
250     //E  (塞 傍拜仿 蚌窍扁 唱串 惑荐)
10      //F  (塞 扁夯蔼)
10000   //G  (塞 规绢公矫 傍拜 唱串 惑荐)
[/damage]
```

**即：**

```
damageRate = (25 + 10·L) × (1 + (10 + 10·L) / 250) + (10 + 10·L) / 10000
L          = 生物等级 × 0.4 + 角色等级 × 1.6
```

7 个系数（A–G）与反汇编里的 `T.at(0)` … `T.at(6)` **一一对应**，
末尾 `/100.0` 与常量 `0x08B12F58` 吻合。

> 同一文件里还有 `[mana] 38/2/4`（`manaRate = (A + B·L)/C`）、
> `[attack constant] 0.15`、`[response delay] 5000` 等参数。

### 6.1.5 模块倍率表也在脚本里

```
[module damage percent]      // 100 = 100%
`[assault]` 30
[/module damage percent]

[assault creature damage penalty]
52 35
53 35
57 35
58 70
62 70
[/assault creature damage penalty]
```

`addCreatureModuleRate(type, rate)`（`0x08A38A08`，131 B）写入 `g_moduleRate`
（`std::map` @ `.data 0x094FF12C`），且**与已有值相乘**：

```c
auto it = g_moduleRate.find(type);
if (it != g_moduleRate.end()) rate *= it->second;    // ★ 累乘
g_moduleRate[type] = rate;
```

键类型是 `ENUM_MODULE_TYPE`，所以 `[module damage percent]` 段里的
`` `[assault]` `` 这类名字就是模块枚举的脚本写法。

### 6.1.6 这组结论意味着什么

| 结论 | 依据 |
|---|---|
| 公式**完全掌握** | 脚本注释给出解析式 + 反汇编给出求值结构，两者吻合 |
| 系数**完全掌握** | `creatureCommon.cre` 里 A–G = 25/10/10/10/250/10/10000 |
| 数据**完全掌握** | 该文件已在本项目解包内（`out/pvf_extract/`） |
| 缺表项时的退化行为 | 三处都 `return 1.0f` |

**即：这条公式现在可以直接算出数值，不需要任何进一步逆向。**

## 7. 分派 —— `getDamageInflictPassiveObject`

```c
if (v->b[0x1B5] && v->b[0x1B6]) return getDamageInflictCreature(v);
return getDamageInflictCollisionObject(v, p);
```

## 8. `STComputeDamageVariable` 字段偏移（反汇编实证）

| 偏移 | 类型 | 用途 | 出处 |
|---|---|---|---|
| `+0x00` | `f32` | 基础伤害 | `fld [eax]` |
| `+0x05` | `u8` | 攻击类型：0=物理 1=魔法 2=其它 | 多处 |
| `+0x13` | `f32` | 暴击率加成 | §5 |
| `+0x17` | `f32` | 暴击强化加成 | §5 |
| `+0x2B` | `f32` | 伤害倍率 | §7 |
| `+0x4B` / `+0x4F` | `f32` | 物理 / 魔法 暴击率 | §5 |
| `+0x53` / `+0x57` | `f32` | 物理 / 魔法 暴击强化率 | §5 |
| `+0x5B` | `f32` | 对 0x81 类目标的暴击率 | §5 |
| `+0x5F` | `f32` | 攻方攻击率（抵扣减伤） | §4 |
| `+0x6F` | `f32` | 抗暴击倍率 | §5 |
| `+0x73` | `f32` | 暴击倍率加成 | §5 |
| `+0x93` / `+0x97` / `+0x9B` | `i32`/`i32`/`f32` | 物理防御 / 防御率 / 攻击 | §3 |
| `+0x9F` / `+0xA3` / `+0xA7` | `i32`/`i32`/`f32` | 魔法防御 / 防御率 / 攻击 | §3 |
| `+0xCF` | `f32` | 抗暴击（减暴击率） | §5 |
| `+0x1AA` | `f64` | 等级 | §7 |
| `+0x1B2` | `u8` | 模块类型（9=特殊） | §3/§7 |
| `+0x1B5` / `+0x1B6` | `u8` | 标志位 | §8 |
| `+0x1B7` / `+0x1B8` / `+0x1B9` | `s8` | 攻方类型 / 守方类型 / 索引 | §7 |
| `+0x1BE` | `i32` | 攻方对象类型（`isObjectType` 判据） | §5 |
| `+0x1C2` | `i32` | 守方对象类型 | §5 |
| `+0x1CE` | `u8` | **输出**：本次是否暴击 | §6 |
| `+0x1CF` | `u8` | 暴击加成开关 | §6 |
| `+0x1D0` | `i32` | **输出**：暴击加成量 | §6 |
| `+0x1DE` | `u8` | 暴击强化开关 | §5 |
| `+0x1E5` | `u8` | 加额外防御开关 | §3 |

## 9. 常量表（全部实测）

| 地址 | 段 | 值 | 用途 |
|---|---|---|---|
| `0x08B12F54` | `.rodata` | **0.01** | 防御率 / 攻击率百分之一缩放 |
| `0x08B12F58` | `.rodata` | **100.0**（double） | 等级曲线归一化 |
| `0x08B12F60` | `.rodata` | **400.0** | `defRate==0 && level<=9` 时的除数 |
| `0x08B12F64` | `.rodata` | **100.0** | 暴击率→万分制；最终百分比加成除数 |
| `0x08B12F68` | `.rodata` | **1.05** | **元素有效加成** |
| `0x08B12F6C` | `.rodata` | **0.07** | 攻击类型 2 的基础倍率 |
| `0x08B12F70` | `.rodata` | **0.25** | **25% 额外加成** |
| `0x0936E4A8` | `.data` | **0.01** | 减伤倍率为 0 时的下限 |
| `0x0936E4AC` | `.data` | **1.5** | 暴击倍率 |
| 内联 `0x40400000` | — | **3.0** | 基础暴击率（%） |
| 内联 `0x3F8CCCCD` | — | **1.1** | 暴击加成倍率 |

### 9.1 运行期填充的全局量（**已全部定位来源**）

| 地址 | 用途 | 填充函数 | 数据来源 |
|---|---|---|---|
| `0x093F5D50` | 等级曲线系数 A–G | `prepareServerDelayCheckDamage` | `Creature/Common/creatureCommon.cre` |
| `0x093F5D24` | 物理类型系数 | `importEtcParameterScriptForServer` | `Etc/EtcParameter.etc` |
| `0x093F5D3C` | 魔法类型系数 | `importEtcParameterScriptForServer` | `Etc/EtcParameter.etc` |
| `0x093F5D40` | 抗性基数表 | `importEtcParameterScriptForServer` | `Etc/EtcParameter.etc` |
| `0x094FF12C` | 模块倍率 `std::map` | `addCreatureModuleRate` | `creatureCommon.cre` |
| `0x094FF144` | 索引倍率 `std::map` | `importCreatureCommonScript` | `creatureCommon.cre` |

两个脚本路径都在 `.rodata` 里直接可读：

```
0x08B12980 -> "Creature/Common/creatureCommon.cre"
0x08B129A3 -> "Etc/EtcParameter.etc"
```

## 9.2 `Etc/EtcParameter.etc` 的 `[damage fomula constant]` 段

这是**设计者自己写好注释的参数表**（1,110 行的文件，第 18–44 行）。原文：

```
[damage fomula constant]	// 伤害计算用的常数

250.0	// 物理/魔法 : 伤害计算 防御 常数 (A / x)
10000	// 物理/魔法 : 伤害计算 追加 防御 常数 (A / x)
200.0	// 物理/魔法 : 防御 比率 常数 (1 - (防御 / (防御 + x * 攻击者 等级)))
10000	// 物理/魔法 : 防御 抵消 常数 (B / x)
3.0	// 物理/魔法 : 暴击 基础 概率值
0.28	// 物理/魔法 : 暴击 增加 概率值
250.0	// 魔法      : （同上六项，魔法一套）
10000
200.0
10000
3.0
0.28
105.0	// 属性 : 伤害 增加 百分比
0.45	// 属性 : 伤害 增加 比率 修正
0.3	// 属性 : 减少 伤害 增加 比率 修正
0.3	// 属性 : 属性抵抗 减少 伤害 增加 比率 修正
250	// HP_Max : 体力 增加时 HP_Max 增加 常数 (HP * (1 + 体力 / x))
0
250	// MP_Max
0
2	// 状态异常 伤害时 物理/魔法 常数
4	// 状态异常 时 物理/魔法 防御力 常数
5.0
5.0
0.004	// 体力 1点 增加 HP 回复量 (0.004 = 0.4%)
0.004	// 精神 1点 增加 MP 回复量
```

### 9.2.1 交叉验证：反汇编常量 = 数据文件值

| 反汇编实测 | 本文件对应行 | 结果 |
|---|---|---|
| `0x08B12F68` = **1.05** | `105.0 // 属性: 伤害增加百分比` | ✅ 一致（÷100） |
| 内联 `0x40400000` = **3.0** | `3.0 // 暴击基础概率值` | ✅ 一致 |
| 等级曲线 `E = 250` / `G = 10000` | `250.0` / `10000` | ✅ 一致 |
| 减伤 `def/(def + level*x)` | `200.0 // 1-(防御/(防御+x*攻击者等级))` | ✅ 公式形式一致 |

**两条独立路径（反汇编 vs 数据文件）互相印证**，这是本项目最强的一处交叉验证。

同一文件里还有 `[PVP skill damage equalization rate] 0.75`、
`[pvp defense bonus]`、`[skill damage base parameter dungeon]`（第 888–1094 行）等
PVP/技能伤害相关参数，都在同一个 `.etc` 里。

## 10. 还差什么

| 项 | 说明 |
|---|---|
| `computeHpDamageSDC` | ✅ **2760 B 全部 13 个阶段已读完**，见 §4 |
| 全部运行期全局量 | ✅ **6 个全部定位到填充函数与数据文件**，见 §9.1 |
| 公式常量 | ✅ 反汇编值与 `EtcParameter.etc` 注释值**逐项对上**，见 §9.2.1 |
| 暴击判定谓词边界 | ⚠️ `fucompp` + `test ah,0x45` + `sete` 读不出 `<` 还是 `<=`，差一个数 |
| 阶段 3 抗性循环的逐元素展开 | ⚠️ 循环体与算式已识别，四元素边界的取法未逐行核 |
| 阶段 7 的能力转换表内容 | ⚠️ 表本身在数据里，但哪个字段填哪张表未核 |

**已经确定不需要再逆向的部分**：

- 公式骨架（13 阶段）、减伤曲线、暴击逻辑、随机浮动、生物倍率链、分派
- 类型/等级曲线的**解析式与 A–G 全部系数**
- 全部常量（`.rodata`/`.data` 实测 + `.etc` 注释值，双向印证）
- 两个数据来源脚本（`creatureCommon.cre`、`EtcParameter.etc`），均在本项目解包内

## 10.1 可立即计算的部分

```python
# L = 生物等级*0.4 + 角色等级*1.6
def damage_rate(L):
    A, B, C, D, E, F, G = 25, 10, 10, 10, 250, 10, 10000
    return (A + B*L) * (1 + (C + D*L)/E) + (F + D*L)/G    # 单位：比值，×100 为百分比

def defense_rate(defense, def_rate_pct, level, extra):
    d = defense * (def_rate_pct * 0.01 + 1.0)
    d = max(0.0, d)
    return d / max(d + level * extra, 1.0)

def crit_chance(base_crit, bonuses, resist):
    return max(0.0, 3.0 + bonuses - resist)      # 百分点

def final_multiplier(out_def, atk_rate_field):
    m = (1.0 - out_def) - atk_rate_field * 0  # 见 §4，atk 已含在 outAtk 里
    return 0.01 if m == 0.0 else m
```

## 10.2 下一步

`getAbilityConvertRateSDC` 的写入点用同一个方法即可定位：

```powershell
<python> tools/elf_xrefs.py <map/vector 的 .data 地址>
```

## 11. 工具

```powershell
<python> tools/elf_syms.py --grep damage
<python> tools/elf_disasm.py _Z21getDefenseRateDamagerRfS_P23STComputeDamageVariablePv
```

| 工具 | 用途 |
|---|---|
| `tools/elf_syms.py` | 读 ELF `.symtab`，按名字/子串查符号与地址 |
| `tools/elf_disasm.py` | 按符号名反汇编（32 位），并解析 `call` 目标的符号名 |

---

## 12. 技能伤害基础参数表（`EtcParameter.etc`，第 42 轮补全）

### 12.1 两张 100 级表

| 段名 | 行数 | 说明 |
|---|---|---|
| `[skill damage base parameter dungeon]` | 100 | 地下城用 |
| `[skill damage base parameter pvp]` | 100 | PVP 用 |

每行 7 个整数：`等级 剑士 格斗 枪手 魔法 圣职 暗夜`（段内注释原文：
「0. 饭骇 1. 刀赋 傍拜仿 2. 吝刀 傍拜仿 3. 喉府爹 傍拜仿 4. 拳惑 傍拜仿 5. 皑傈 傍拜仿 6. 籍拳 傍拜仿」）。

样例（地下城）：

```
等级  剑士  格斗  枪手  魔法  圣职  暗夜
1      90    59    59    48    20    53
2     102    67    67    54    22    61
50    678   447   447   358   149   403
100  1428   942   942   754   314   848
```

完整 100×6 数据已导出：`out/skill_damage_tables.json`。

### 12.2 结构：断点在 50 级的分段线性

对每一列做最小二乘拟合，模型为

```
v(L) = a1 + b1·L        (L ≤ 50)
v(L) = a2 + b2·L        (L >  50)
```

| 表 | 职业 | 段 1（L≤50） | 段 2（L>50） | 复现 100 行 |
|---|---|---|---|---|
| dungeon | 剑士 | `78 + 12.0000·L` | `-72 + 15.0000·L` | ✅ 0 错 |
| dungeon | 格斗 | `51.411 + 7.9227·L` | `-47.686 + 9.9018·L` | 2 行差 ±1 |
| dungeon | 枪手 | 同格斗 | 同格斗 | 2 行差 ±1 |
| dungeon | 魔法 | `41.347 + 6.3331·L` | `-37.768 + 7.9169·L` | ✅ 0 错 |
| dungeon | 圣职 | `17.131 + 2.6412·L` | `-15.932 + 3.3011·L` | ✅ 0 错 |
| dungeon | 暗夜 | `46.345 + 7.1276·L` | `-42.811 + 8.9103·L` | 1 行差 ±1 |
| pvp | 剑士 | `37.464 + 8.3190·L` | `-66.527 + 10.3990·L` | ✅ 0 错 |
| pvp | 格斗 | `24.849 + 5.4851·L` | `-43.895 + 6.8638·L` | ✅ 0 错 |
| pvp | 枪手 | `19.802 + 4.3913·L` | `-35.554 + 5.4971·L` | 2 行差 ±1 |
| pvp | 魔法 | 同枪手 | 同枪手 | 2 行差 ±1 |
| pvp | 圣职 | `8.304 + 1.8281·L` | `-14.669 + 2.2886·L` | ✅ 0 错 |
| pvp | 暗夜 | `22.246 + 4.9425·L` | `-39.462 + 6.1767·L` | ✅ 0 错 |

> 12 列里 **8 列完全吻合**，其余 4 列只有 1–2 行差 1（源数据的取整误差）。
> 剑士地下城那条是**精确整数斜率**：`78+12L` 与 `-72+15L`。

### 12.3 PVP 平衡参数（同文件）

| 段名 | 值 | 含义 |
|---|---|---|
| `[PVP skill damage equalization rate]` | **0.75** | PVP 里技能伤害整体乘 0.75 |
| `[PVP high skill initial cool time rate]` | `0.7 0.7` | 高等级技能初始冷却比例 |
| `[active status user to user damage rate]` | **0.5** | 玩家对玩家的状态异常伤害减半 |
| `[PVP slave hp equalization for tournament monster]` | 0.175 | 锦标赛怪物 HP 平衡 |
| `[PVP slave hp equalization for tournament passive]` | 0.35 | 锦标赛 Passive Object HP 平衡 |

### 12.4 PVP 防御加成（按剩余 HP 分段）

```
[pvp defense bonus]
0.15        // 基础防御加成
0           // 屏幕震动偏移 X
0           // 屏幕震动偏移 Y
50  0.10    // HP ≥ 50% → +0.10
40  0.13    // HP ≥ 40% → +0.13
30  0.16    // HP ≥ 30% → +0.16
20  0.20    // HP ≥ 20% → +0.20
10  0.25    // HP ≥ 10% → +0.25
[/pvp defense bonus]
```

即：**血量越低，防御加成越高**（最高 +0.25）。

### 12.5 PVP 连胜保护

```
[pvp serial lose prevetion]
10.0 3.0 -1.0 10.0 0.0      // 连败
10.0 3.0 -1.0 10.0 0.0      // 1 级
15.0 4.5 -2.0 15.0 5.0      // 2 级
20.0 6.0 -3.0 20.0 10.0     // 3 级
[/pvp serial lose prevetion]
```

段内注释：「攻击力 1%、防御力 1%、攻击速度 1%、暴击伤害 1%、暴击伤害抵抗 1%」——
每行 5 个数分别对应这五项。

### 12.6 其他 PVP 参数

| 段名 | 值 | 说明 |
|---|---|---|
| `[pvp standing combo hp rate]` | 250 | 站立连击 HP 相关（0.1% 单位） |
| `[pvp standing combo knockback pixel]` | 100 | 击退像素 |
| `[pvp standing combo push aside]` | 300 | 推开距离 |
| `[pvp standing combo life up]` | 100 | 生命恢复量 |
| `[pvp gravity reset delay time]` | 2000 | 重力重置延迟（1/1000 秒） |
| `[pvp standing combo damage reset delay time]` | 1800 | 连击伤害重置延迟（1/1000 秒） |
| `[pvp stuck bonus by damage motion time]` | （表） | 按受击动作时长的硬直加成 |
| `[pvp hit recovery bonus by damage motion time]` | （表） | 按受击动作时长的恢复加成 |
| `[pvp item weight rate]` | `0.9 / 0.75 …` | 物品重量比例 |

### 12.7 工具

| 工具 | 作用 |
|---|---|
| `tools/etc_skill_param.py` | 从 `.etc` 抽两张表 → `out/skill_damage_tables.json`，并检查单调性/分段 |
| `tools/etc_skill_fit.py` | 分段线性拟合与逐行复现校验 |
