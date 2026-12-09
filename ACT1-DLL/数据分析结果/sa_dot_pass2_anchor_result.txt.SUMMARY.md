# sa_dot_pass2 结论 — DOT 三个候选锚点反编译 & 最优 hook 定案

> 来源: `sa_dot_pass2_anchor_result.txt`（三候选全量反编译+反汇编）+ `sa_dot_pass3_result.txt`（上游调度 sub_4D10F0）。
> 库副本: `<GAME_DIR>`（sa_hostrule.i64 的副本, ImageBase 0x400000）。

---

## 关键架构定案（子函数家族）

三者**不是**三个独立事件，而是同一个**每角色 ActiveStatus 状态 tick 调度器** `sub_4D10F0@0x4D10F0` 的 switch 分支：

```
sub_4D10F0(a1@ecx, a2@ebx, a3@edi)      // a1 = 该受状态影响的角色对象 (CNUser/CNCharacter)
  switch ( *(a1+4) )                     // 状态事件码
    case 2  → sub_4D0960   // 中毒 (Poison: PoisonFloor1/2 ani)
    case 9  → sub_4CF6B0   // 出血/燃烧类 HP 扣血 + 红字
    case 0xB→ sub_4CF1E0   // 状态扣血综合 (BloodDrop + 红字)
    case 1/7/8/0xD/...      // 其他状态 tick
```

- `sub_4D10F0` 直接 xref = **0**（空）→ 它是经 **vtable/函数指针间接调用**（每角色每个 tick 调一次），因此三候选各自只能由它到达。
- 三兄弟都长这样：先遍历 `a1+56..a1+60` 的 108 字节步长的"伤害来源链表"，累加掉血量，最后调用 `sub_470ED0(...)` 生成红字飘字。

---

## 逐候选结论

### 候选A: sub_4CF1E0 @0x4CF1E0（switch case 0xB）
| 项 | 结果 |
|---|---|
| 调用约定 | `__usercall`（`_DWORD *a1@ecx, int a2@ebx, int a3@edi`），非 cdecl/thiscall |
| 参数 | 3：a1@ecx=受害角色对象，a2@ebx、a3@edi=辅助（场景/位置上下文） |
| 目标对象 | a1@ecx 即受害者；`a1[12]`=*(a1+0x30) 是其场景/归属子对象 |
| B75A14 归属指令 | `0x4CF463 mov edx,B75A14` → `0x4CF46D cmp edx,ebx` → `0x4CF46F setnz cl` |
| 构建标志指令 | `0x4CF480 setnle dl`（v8>0）+ `0x4CF487 or ecx,20h`（FONT_HP） |
| 入口字节(12) | `55 8B EC 6A FF 68 1C 27 96 00 64 A1` → **前4字节 55 8B EC 6A FF，hookLen=5 完美（E9+trampoline）** |
| 建筑/环境 | 有 `RTTI ActiveObject/CollisionObject` 动态 cast；无显式"建筑排除"，靠 `*(a1+0x30)==B75A14` 自然过滤（建筑非玩家→flag bit1=0） |

### 候选B: sub_4CF6B0 @0x4CF6B0（switch case 9）
| 项 | 结果 |
|---|---|
| 调用约定 | `__usercall`（`int a1@ecx, int a2@ebx`），返回 al |
| 参数 | 2 |
| 目标对象 | a1@ecx=受害角色；a1+48=场景 `a1[12]` |
| B75A14 归属指令 | `0x4CF981 cmp ds:B75A14, esi` → `0x4CF987 setnz dl` |
| 构建标志指令 | `0x4CF992 setnle cl` + `0x4CF997 or edx,20h` |
| 入口字节(12) | `55 8B EC 83 EC 1C 57 8B F9 8A 47 45` → **前5字节 55 8B EC 83 EC，hookLen=5 完美**（无 SEH，最干净） |
| 建筑/环境 | 同上，ActiveObject cast + 靠归属过滤 |

### 候选C: sub_4D0960 @0x4D0960（switch case 2, 中毒）
| 项 | 结果 |
|---|---|
| 调用约定 | `__usercall`（`int a1@ecx, int a2@ebx, int a3@edi`），返回 al |
| 参数 | 3 |
| 目标对象 | a1@ecx=受害角色；a1+48=场景 |
| B75A14 归属指令 | `0x4D0C3A cmp ds:B75A14, edi` → `0x4D0C40 setnz dl` |
| 构建标志指令 | `0x4D0C4B setnle cl` + `0x4D0C50 or edx,20h` |
| 入口字节(12) | `55 8B EC 6A FF 68 EC 27 96 00 64 A1` → **前4字节 55 8B EC 6A FF，hookLen=5 完美** |
| 建筑/环境 | 特有：`PoisonFloor1/2.ani` 地面效果对象直接由本函数创建（`sub_40CD60("PoisonFloor1.ani")`）；归属位同样决定这是否是"玩家中毒的扣血红字" |

---

## 归属识别（任务点2 关键修正）

任务建议 `*(obj+0x3E4)==B75A14`。**三候选入口处对象是"角色 a1"，不是飘字记录**，其归属判断在代码里用的是 `dword_B75A14 == a1[12]（*(a1+0x30)）`，即：
> **hook 入口处读 `ecx`（=a1/受害者），判 `*(ecx+0x30) == dword_B75A14` → 即为玩家的 DOT 扣血。**

`+0x3E4` 那条规则属于 sub_470ED0 生成的**飘字记录对象**（另一个结构），不在本三函数入口可用。若坚持入口用偏移，正确偏移是 **+0x30**（高置信：与三函数标志构建指令内比较完全一致）。

---

## 建筑/环境过滤（任务点5）

三候选**都没有**像 sub_470ED0 那种"可破坏物/建筑"显式分支。对 DOT 而言天然正确：建筑/陷阱的扣血也会经过它们，但 `B75A14 == *(a1+0x30)` 只在"受害者==玩家"时为真，非玩家一律不触发震动。**无需调用者返回地址特征过滤**——归属位本身就是过滤器。唯一注意：sub_4D0960 尾部会创建 `CNRDPooledObject` 环境地面动画（PoisonFloor），但它不触发红字（不经 by-belonging 归玩家），不构成误触发。

---

## 最优锚点推荐

**单一锚点（覆盖全部 DOT, 推荐）: `sub_4D10F0 @0x4D10F0`**
- 判定逻辑（hook 入口, `__usercall`）：
  ```
  a1 = ecx                       // __usercall, a1 在 ecx（disasm 确认 `mov esi,ecx` 后 `mov eax,[esi+4]`）
  if ( *(DWORD*)(a1+0x30) == dword_B75A14 )   // 归属玩家
     && *(DWORD*)(a1+4) ∈ {1,2,7,8,9,0xB}      // 伤害型状态码（可只留 2,9,0xB）
      → 触发 DOT 震动
  ```
- **hookLen=5**：入口 `55 8B EC 6A FF ...`（push ebp;mov ebp,esp;push -1），E9 rel32 + trampoline 重放前5字节后跳回 0x4D10F0+5。
- 精度：覆盖中毒/出血/燃烧全部 DOT 掉血红字（这三候选 + 未列出的 case1/7/8 也走本调度器）；过滤：`*(a1+0x30)==B75A14` 保证只玩家触发。
- 性能：每角色每 tick 间接调用一次，hook 里仅 2 次内存读+1 次比较，开销可忽略。
- 局限：入口处看不到 `v>0`（掉血为正）的符号位（它在函数内部 `setnle` 才算出），故该判定是"玩家正处于 DOT 掉血状态 tick"，等价于玩家掉血（状态类扣血恒为正）；若想严格卡 `(v>0)`，见下方案 B。

**更高精度备选: 三兄弟入口 `0x4CF1E0 / 0x4CF6B0 / 0x4D0960` 各下 5 字节 hook**
- 每个入口同样 `ecx`=受害者、`*(ecx+0x30)==B75A14` 判归属；入口字节均为 5 字节 E9 可 hook。
- 在 DLL 内再按入口地址区分中毒/出血/燃烧（可选）。
- 缺点：要装 3 个 hook、且若未来新状态加 case 会漏（不比方案A稳）。

**最终建议**：采用**方案A（sub_4D10F0 入口单锚点）**, 震动 DLL 判定 = `*(ecx+0x30)→==B75A14`（归属玩家）**且** `*(ecx+4)→∈{2,9,0xB}`（DOT 伤害码），再加 DLL 内时间窗去抖。如需区分 DOT 类型可读 `*(ecx+4)`。

---

## 产出文件
- 原始: `sa_dot_pass2_anchor_result.txt`（65008 字节, 三候选全量反编译+disasm）
- 原始: `sa_dot_pass3_result.txt`（上游调度/寄存器上下文）
- 本摘要: `sa_dot_pass2_anchor_result.txt.SUMMARY.md`
