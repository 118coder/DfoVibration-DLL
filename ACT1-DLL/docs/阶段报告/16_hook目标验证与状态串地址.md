# 16_hook目标验证与状态串地址（联调前最终验证）

> 日期：2026-08-31 ｜ 原始数据：`数据分析结果\sa_verify_result.txt`
> 方法：主库独立拷贝 `work\sa_verify.i64` + `idat -A -S"work\sa_verify.py"`（不写回主库），
> 证据 = 函数指令头枚举 + `idautils.Strings()` + 全段原始字节扫描 + 反编译 + 调用点现场。

## 一、结论（先行）

### 1.1 六个 hook 目标开头与建议 hook 长度【已证实】（get_func 均 OK，指令头 IDA 解码）

| 函数 | 地址 | 开头 24 字节（hex，前 8~10 字节） | 开头指令 | 序言判定 | 建议 hookLen |
|---|---|---|---|---|---|
| sub_433890 事件发送器 | 0x433890 | `55 8B EC 8B 45 08 56 57 BF 48 87 99 00 8B F0 B9 ...` | push ebp / mov ebp,esp / mov eax,[ebp+arg_0](3B) / push esi | 标准序言 | **6 字节**（3 字节处是第 3 条指令头，5B 钩子会截断它） |
| sub_4E6DA0 播报层 | 0x4E6DA0 | `55 8B EC 83 EC 0C 8B 45 08 53 56 33 DB 3B C3 57 ...` | push ebp / mov ebp,esp / sub esp,0Ch(3B) / mov eax,[ebp+arg_0] | 标准序言 | **6 字节** |
| sub_4D2C50 加分汇聚 | 0x4D2C50 | `55 8B EC 56 8B F1 8B 0D F0 D6 B5 00 57 83 C1 10 ...` | push ebp / mov ebp,esp / push esi(1B) / mov esi,ecx(2B) / mov ecx,[dword_B5D6F0] | 标准序言（thiscall 风格） | **6 字节** |
| sub_4E8520 技巧语音层 | 0x4E8520 | `55 8B EC 6A FF 68 10 36 96 00 64 A1 00 00 00 00 50 ...` | push ebp / mov ebp,esp / push 0FFFFFFFFh(2B；offset3) / **push offset SEH_4E8520(5B；offset5)** | 标准序言 + MSVC SEH | **5 字节**（第 5 字节恰好是下一条指令头） |
| sub_4E3B40 结算震动实体 | 0x4E3B40 | `56 8B F1 8B 86 34 09 00 00 85 C0 0F 84 8C 00 00 00 ...` | push esi(1B) / mov esi,ecx(2B) / mov eax,[esi+934h](6B) | **非标准**（无 ebp 帧，thiscall 头） | **9 字节**（5 字节钩子会截断 6B 指令，需 9B 到边界） |
| sub_4BCA70 R_STAGE_FINALE 发送者 | 0x4BCA70 | `55 8B EC 56 8B F1 8B 06 57 FF 90 EC 02 00 00 8B C8 ...` | push ebp / mov ebp,esp / push esi(1B) / mov esi,ecx(2B) / mov eax,[esi](2B) | 标准序言（thiscall 风格） | **6 字节** |

> 要点：6 个目标**没有**「开头 push imm32(5B)」型函数；除 sub_4E3B40 外均为 push ebp/mov ebp,esp 标准序言。
> 除 sub_4E8520（5B）与 sub_4E3B40（9B）外，hookLen 统一为 6 字节。
> 钩子覆盖 = `E9 <rel32>`（5 字节）+ 其余字节填 NOP 到 hookLen，trampoline 拷贝 hookLen 字节后 `jmp orig+hookLen`。

### 1.2 六个状态串精确地址【已证实】——其中三个推断地址需要**修正**

双证据：`idautils.Strings()` 命中 + 全段原始字节扫描唯一命中（窗口 0xA83000–0xA84700 与全段结果一致）。

| 串 | 前序推断 | 实测地址 | 判定 |
|---|---|---|---|
| RESULT_COME | 0xA84340（推断） | **0xA84330** | ❌ 修正（−0x10） |
| DEFEAT_DOWN_LOOP | 0xA843B0（推断） | **0xA8433C** | ❌ 修正（−0x74） |
| VICTORY_UP_LOOP | 0xA84390（推断） | **0xA84350** | ❌ 修正（−0x40） |
| RANK_UP | 0xA84360 | 0xA84360 | ✅ 证实 |
| RESULT_SCORE_UP_LOOP | 0xA844EC | 0xA844EC | ✅ 证实 |
| R_STAGE_FINALE | 0x99FBD0 | 0x99FBD0 | ✅ 证实 |

邻居布局（同段连续，验证修正合理性）：
`0xA84330 RESULT_COME(12)` → `0xA8433C DEFEAT_DOWN_LOOP(16)` → `0xA84350 VICTORY_UP_LOOP(16)` → `0xA84360 RANK_UP(8)` → `0xA84368 RESULT_CHARACTER(17)` → … `0xA844C4 RESULT_RANK2` → `0xA844D4 RESULT_RANK1` → `0xA844EC RESULT_SCORE_UP_LOOP(21)`。
`R_STAGE_FINALE(15)` @ 0x99FBD0，邻域 0x99FC00 ELVEN_GATE。

> 含义：filter 字符串比较（strncmp 或内容哈希）不受影响；若依赖 **xref 定位发送点**或**按地址过滤**，必须以本表实测地址为准。
> 先前 04_实现方案.md 中「0x87200B 发送 VICTORY_UP_LOOP / 0x87202B 发送 DEFEAT_DOWN_LOOP」为发送点（代码区），与串地址（数据区）无关，可继续沿用。

## 二、调用约定核查【已证实】（反编译 + 调用点 push 序列双证据）

### 2.1 sub_433890（统一事件发送器）
- 反编译签名：`const char *__cdecl sub_433890(const char *a1, int a2, int a3, int a4)` → **cdecl，4 个栈参**。
- 头部 `mov eax, [ebp+arg_0]` ⇒ a1（name 指针）= **入口 [esp+4]**（= [ebp+8]）。
- 函数体：`strcmp(a1, &szPassword) != 0` 时转调 `sub_90DF30(a1, 0, a3, a4, 0, 0xFFFF, a2, 0)`。
- XrefsTo = **715**（全局热事件点，名符其实）。
- 调用点实证（0x40FB74 等）：靠后位置 `push offset "CHARACTER_CREATED"`（name 最后压栈、最接近调用）→ name 是第 1 参。✅

**DLL stub 取参：hook 入口处 `[esp+4]` 即 name 指针。**

### 2.2 sub_4E6DA0（播报层）
- 反编译签名：`int __thiscall sub_4E6DA0(int this, int a2, int a3)` → **thiscall，this 在 ecx**（头部 `mov esi, ecx` 于 0x4E6DB0；`mov eax,[ebp+arg_0]` 后 `cmp eax, ebx / jnz` 即 `if (a2 != 0)` + `switch(a2)`）。
- ⇒ **a2 = 第 1 个栈参 = 入口 [esp+4]**（[ebp+8]=arg_0）；a3 = [esp+8]。
- 调用点实证（3 个：0x4810EC / 0x4847BE / 0x4AA4B3）均为先 `mov ecx, <this>` 再 push 2 个参数。✅
- XrefsTo = 8（窄用途，播报层专用）。

**DLL stub 取参：a2 在 `[esp+4]`（≠ [esp+8]），this 在 ecx——修正了「a2=[esp+8]」的疑虑。**

## 三、证据摘录

sub_433890 伪代码（反编译成功）：
```c
const char *__cdecl sub_433890(const char *a1, int a2, int a3, int a4)
{
  result = a1;
  if ( strcmp(a1, &szPassword) != 0 )
    return (const char *)sub_90DF30(a1, 0, a3, a4, 0, 0xFFFF, a2, 0);
  return result;
}
```

sub_4E6DA0 伪代码（反编译成功）：
```c
int __thiscall sub_4E6DA0(int this, int a2, int a3)
{
  result = a2;
  if ( a2 != 0 ) { switch ( a2 ) { case 1: sub_8E7C70(33); ... } }
}
```

## 四、下一步建议（联调）

1. **地址换算**：DB 基址 0x400000（min_ea=0x401000），DLL 内目标 = `module_base + (ea − 0x400000)`；若 DNF.exe 以首选基址加载则绝对地址直接可作偏移基准。
2. 六个函数按 1.1 表 hookLen 覆盖（5B JMP + NOP 填充）；trampoline 原样搬移开头 hookLen 字节后回跳。
3. 事件过滤优先 `strncmp`（内容比较）→ 串地址修正对本方案无副作用；如需按地址过滤请用 1.2 实测表。
4. sub_4E6DA0 播报判定：stub 里读 `[esp+4]` 得 a2，2=连击 / 3=被击 / 5=击杀 / 6=STYLE / 7=TECHNIC（前序已确认语义，本次复核调用约定后可直接实现）。
5. sub_4E3B40 为 thiscall 无帧头，9 字节覆盖；该函数是结算震动实体（GetTickCount 衰减逻辑 @[esi+934h]），如需深度联动保留其调用链。

## 五、遗留/风险

- 三个推断串地址已修正（1.2 表），旧文档中 0xA84390/0xA843B0/0xA84340 引用作废。
- sub_433890 内部转调 sub_90DF30 无 add esp（stdcall 风格被调方），hook 本函数不受影响。
- 字符串段名在 DB 中显示为 `nsn`（自动名，非标准 .rdata 命名），不影响定位。