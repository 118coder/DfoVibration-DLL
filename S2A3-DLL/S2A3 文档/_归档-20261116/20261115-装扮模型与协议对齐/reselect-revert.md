# 重选（cmd7 → cmd4 再进）后穿戴回退 —— 根因分析 + 最小实验清单

> 任务：查清「客户端重选角色后，装备+装扮回退」的根因，给出最小可验证实验清单；只读分析，不改代码、不碰数据库、不开客户端/服务端。
> 本轮**只写了本文件**。辅助工具都落在系统 `%TEMP%`（capstone 临时目录、代码片段的迷你 PE 包装、`items.db` 只读副本），没有写项目/工作区里的其它文件，也没有改 `02-模拟服务端`、`tools\`、数据库或任何进程。
> 时间：2026-11-15 00:0x–01:0x（Asia/Shanghai）。

---

## 0. 一句话结论（先给答案）

**最可能根因（置信度：中）**：不是"装备段格式/内容不对"，也不是"真服多发了一个重置包"，而是**客户端重进世界时 per-uid 用户实体（`CNUser`/可绘制 actor）的创建—套用时序**：

- noti2 subtype0 的实体信息**每帧都会**被解析并**先整体拷贝**进该用户的持久 `CUserInfo`（`[CNUser+0x14]`，含 26 槽装备数组，`0x4629B5 call 0x465C50`）；
- 但**真正作用到可绘制 actor 的那一步受 `[CNUser+0x2E8] != 0` 门控**：`0x4629D9 mov esi,[edi+0x2e8]` → `0x4629DF cmp esi,ebx` → `0x4629E4 je 0x462B09`（actor 为空就整段跳过），非空才 `0x4629FD call [edx+0x6B8]`（actor→套用 CUserInfo）；
- 而"自己"的**实体创建**只在 `[selfUser+0x2E8] == 0` 时才发生：`0x461EE3 cmp [esi+0x2e8],0` → `0x461EE9 jne 0x461EFE`（已存在就跳过）→ `0x461EF6 call 0x444820`。
- 重选后客户端会走一轮自己的世界/实体 teardown+重建；我们的全量 noti2 到达时若 actor 处于已销毁/未建窗口，则**只更新了 `CUserInfo`、没有落到 actor**；重进世界时 actor 若按默认外观快照建立，装备/装扮就回退。登录是"冷启动"路径，actor 在登录实体创建流程里由 `0x444820` 建出，套用链成立 → 外观正确。

**加重的数据因素（置信度：低→中，需实验判）**：`items.db` 里同一 itemId 同时存在于背包和 equipslot（本轮只读解码已确认 8 件装备 + 1 件装扮重复），重选时服务端又重发 noti13 type=0（背包 17 行）。这会让客户端重建物品对象时把"已穿"物品也视为背包物，与用户看到的"又变回在背包/装扮页里的样子"吻合；但从静态看 **noti13 handler 并不写装备数组**（写装备数组的只有 noti2 路径），所以它更像"观感/物品归属"问题，不是直接覆盖穿戴数组的机制。

**为什么上一轮"改增量"没用（已定位）**：`N2_EQUIP_DELTA` 只作用于 `rows is not None`（客户端 cmd19 穿/脱触发）的路径（`game.py L3173-3184`）；登录和重选走的是 `rows=None` → 全量路径（`game.py L3185-3189/L3233`）。日志里重选时实际发的就是 `equip-changed-noti2 full rows=10`（见 §2.2），所以增量改动**在原理上就碰不到重选回退**。

---

## 1. 现象复述

- 用户实测（任务给定）：登录进城镇时人物外观正确（装备/装扮在模型上）；**cmd7 回选角 → cmd4 再进**后，装备/装扮回到"在背包/装扮页里"的状态，模型上不显示。
- 本轮无法复现观察（服务端/客户端都被 lead 停了，任务要求不准启动）；下面全部是从**服务端日志、真实服抓包、客户端静态反编译、DB 只读解码**得到的证据。
- 现场配置痕迹：最近一次服务端运行环境可见 `WORN13=1 WORN_IMMEDIATE=1`、`AVATAR_TEST=10`、`AVATAR_LIST_EVERY=1`、`CARGO_LIST=1`（由日志反推，见 §2），并且 `_probe/equip_replay.txt`、`_probe/worn_avatar.txt` 两个探针文件仍在（§2.4）。

---

## 2. 证据 A：服务端日志（最近一次真实会话 session=11648，2026-11-14 23:56–23:59）

日志：`02-模拟服务端\logs\game.log`。这个会话里一共 4 次进世界：首登 23:56:53、重选 23:57:20、重选 23:57:49、重选 23:58:33，正好可以逐批对照。

### 2.1 首登批次（L159716–L159721）

```
L159716 23:56:53 SENT item-list-noti13 type=0 count=17 bytes=460
L159717 23:56:53 SENT item-list-noti13 type=1 count=10 bytes=618
L159718 23:56:53 SENT item-list-noti13 type=2 count=0  bytes=20
L159719 23:56:53 SENT item-list-noti13 type=7 count=0  bytes=18
L159720 23:56:53 SENT item-list-noti14 type=7 count=0  bytes=18
L159721 23:56:53 SENT own-character-noti2 equips=10 bytes=265 opcode=2
```

### 2.2 最后一次重选批次（L160885–L160905）

```
L160885 23:58:32 RETURN_TO_SELECT session=11648
L160886 23:58:32 SENT return-to-select-ok bytes=16 opcode=7
L160887 23:58:32 SENT character-list-after-cmd7 roles=20 bytes=1258 opcode=2
L160892 23:58:32 PLAIN opcode=4 body=11 00 00 00 …                 ← 客户端 cmd4（选 index 0x11）
L160893 23:58:32 SELECT_CHARACTER index=17 role=test01 … uniqueId=24
L160894 23:58:32 SENT select-character bytes=197 opcode=4
L160896 23:58:33 SENT item-list-noti13 type=0 count=17 bytes=460
L160897 23:58:33 SENT item-list-noti13 type=1 count=10 bytes=618
L160898 23:58:33 SENT item-list-noti13 type=7 count=0  bytes=18
L160899 23:58:33 SENT item-list-noti14 type=7 count=0  bytes=18
L160900 23:58:33 SENT own-character-noti2 equips=10 bytes=265 opcode=2
L160901 23:58:33 SENT skill-info-noti19[select] bytes=70 opcode=19
L160902 23:58:33 SENT party-roster-noti2 bytes=238 opcode=2
L160903 23:58:33 SENT fatigue-noti36 bytes=23 opcode=36
L160905 23:58:33 SENT quest-list-noti21 select count=19 bytes=56 opcode=21
```

**判据**：重选批与首登批除了 `type=2`（金库，一次性开关 `_cargo_cap_sent`）之外，**包序/条数/字节数完全相同**，且 `own-character-noti2 equips=10 bytes=265` 在两次里完全一样。→ **服务端在重选时确实把完整装备段（10 行）又发了一遍**；从"服务端发了什么"这一层看不出差异。

### 2.3 每次进世界还有第二条全量实体（0.7s 延迟）

同一会话每个入口都有 `equip-changed-noti2 full rows=10 (enter-world) bytes=265`：

```
L159959 23:56:54  equip-changed-noti2 full rows=10 (enter-world)   ← 首登
L161148 23:58:34  equip-changed-noti2 full rows=10 (enter-world)   ← 最后一次重选（在 POSITION/noti23/24/3 之后、op136 之后）
```

来源：`game.py L6846-6848` 在每次 cmd4 成功后起 `_late_equip_refresh(0.7s)` 线程 → `_refresh_own_equips('enter-world')`（`game.py L3089-3100`，`rows=None` 走全量 L3185+）。也就是说**每个入口实际会发 2 条全量自身实体**（选角批内 1 条 + 0.7s 后 1 条）。

### 2.4 两个探针仍在生效（实验必须先关）

```
L161181 23:58:35 SENT EQUIP_REPLAY bag+fake slot=13 id=2684078 bytes=486 opcode=13
L161182 23:58:35 SENT EQUIP_REPLAY reply bag=13 -> equip=0 id=2684078 bytes=26 opcode=19
L161183 23:58:35 SENT EQUIP_REPLAY bag-restore bytes=460 opcode=13
```

- `_probe/equip_replay.txt` 存在（0B，2026-11-14 21:15）→ 每次进世界 2s 后伪造一次"穿上并回 cmd19 应答"（`game.py L3102-3153`、线程启动 `L6850-6855`）。
- `_probe/worn_avatar.txt` 存在（0B，2026-11-14 20:55）→ 影响 `worn()` 的装扮槽路径（`game.py L874-889`）。
- 历史文档 `05-分析成果\noti2分发与自角色_实证_20261114.md` §13.1 A-1 记录过 EQUIP_REPLAY"9 格没亮、外观无变化→被客户端忽略"，但它每次进世界都发异常包，做根因实验前应当先关掉，否则日志/现象不干净。

---

## 3. 证据 B：真实服抓包（重选批 vs 首登批同构，没有额外"重置包"）

文件：`tools\bicap4.jsonl`（真实服，505 帧，ws2_32 双向；S2C body 按 `g7`/`zlib` 解码）。同一 socket（`s=7428`）内就是「登录→选角→进城镇→移动→回选角→重登」：

| 批 | jsonl 行 | 关键序列（op / 整帧长） |
|---|---|---|
| 第 1 次进世界 | 16–48 | op4(110)→op13(174/18/20/18)→op2 subtype0(159/157/173/273/128)→op2 subtype1(173)→op19(70)→…→op136(15)→op97(21)→op53(24) |
| cmd7 后第 2 次进世界 | 36–101 | 行 69 `op7 cls1 len=16`（cmd7 应答）→ 行 70 `op2 subtype2`（角色列表）→ 行 71 `op4(116，body 101B)`→op13(174/18/20/18)→op2 subtype0(159/157/173/273/128)→op2 subtype1(173)→op19(70)→…→op136(15)→op97(21)→op53(24) |

**判据**：真实服在重选后的进世界批与首登批**结构相同、长度相同**（op13 四张表、5 个 subtype0 实体、subtype1、op19 等全都在；没有 op3/noti24/noti2 额外"重置"包插进来）。→ 真服客户端只靠同样的数据就能在重选后保持外观，**假设 C"我们缺一个重新应用/重置用户的包"在"登录批缺 opcode"这一层被否证**。同时这也说明：登录批里我们自加的 noti23/24/3 提前（真服在 op136 之后 7s 才发 op24）不是本次回退的必要条件（真服批里根本没有这些包）。

（补充：真实服 op2 subtype0 的增量行为见 `_tmp/op2-decode.md`：换装后只发变更槽，登录/选角发全量；209 帧的装备段 slot 只出现 0–10，`flags` 全 0。我们的"全量"在选角路径与真服一致。）

---

## 4. 证据 C：客户端静态反编译（DNF_unpacked.exe）

### 4.0 目标与方法

- 目标：`01-客户端\DNF_unpacked.exe`，53,215,232 B，SHA-256 `a977422ab1ef40a29e9ec04d768ea6ffcf4cd712ae133e20884e8b42afcb2fc9`，PE32 x86，image base `0x400000`（与历史文档一致）。
- 直接对 53MB 全量做 Ghidra 导入太慢（REA/CLI 全量导入超过 15 分钟仍未完成，已中止）。改用**代码片段迷你 PE**：把目标 VA 区间按原 RVA 塞进一个最小 PE 再交给 REA/Ghidra 12.1.4 反编译，秒级完成；片外调用目标显示为 `func_0x...` 未解析（不影响控制流/结构判断）。辅助脚本用 `%TEMP%` 里的 capstone 5.0.7（临时安装，不在项目内）。
- 证据（REA Evidence ID）：
  - `ev_9bccaafc0844138ef138757bf94dafb7213768490f21b265af066f7ea5ac90cf` —— `FUN_00460ff0`（noti2 handler）伪代码；
  - `ev_fc6c98fb4c698a1bdd608568d3025d6c909e5273372392ed17817088498ef795` —— `FUN_00465c50`（CUserInfo copy assignment）；
  - `ev_285cb7f78de0d99dc198f91aa4709798cc6df3b4ef1ad8618ad03b591efa2ceb` —— `FUN_0041cbb0`（cmd7 handler，函数体被截断）。

### 4.1 noti2 subtype0 的「自己」分支（`0x460FF0`）

```
0x461EB2  0FB755E0        movzx edx, word ptr [ebp-0x20]     ; 包头 uid
0x461EB6  3BF2            cmp   esi, edx
0x461EB8  7559            jne   0x461F13
0x461EBA  385DF2          cmp   byte ptr [ebp-0xe], bl       ; subtype==0?
0x461EBD  7554            jne   0x461F13
0x461EBF  A1649B9901      mov   eax, dword ptr [0x1999b64]   ; G（世界/用户管理器）
0x461EC4  8D702C          lea   esi, [eax+0x2c]              ; &G->selfUser
0x461EC9  391E            cmp   dword ptr [esi], ebx
0x461ECB  7514            jne   0x461EE1
0x461ED2  E8C94DAF00      call  0xf56ca0                     ; 取自己的 user id
0x461EDA  E8015F1800      call  0x5e7de0                     ; 按 uid 取/建 CNUser
0x461EDF  8906            mov   dword ptr [esi], eax
0x461EE1  8B36            mov   esi, dword ptr [esi]         ; CNUser
0x461EE3  399EE8020000    cmp   dword ptr [esi+0x2e8], ebx  ; ★ 可绘制实体存在？
0x461EE9  7513            jne   0x461EFE                    ; 存在 → 跳过创建
0x461EEB ...            push  [ebp-0x20]（uid）
0x461EEF  8D8D68FCFFFF    lea   ecx, [ebp-0x398]            ; 刚解析的 CUserInfo
0x461EF5  51              push  ecx
0x461EF6  E82529FEFF      call  0x444820                    ; ★ 创建实体（VM: jmp 0x1E3A70A）
```

判据：**"自己"分支的实体创建只发生在 `[CNUser+0x2E8]==0`**；已存在时该分支什么都不做。

### 4.2 解析出的实体信息 → 持久 CUserInfo 的整份拷贝（对**所有**用户、**每帧**执行）

```
0x46294A  3BFB            cmp  edi, ebx                ; user==null 跳过
0x4629A9  8D8D68FCFFFF    lea  ecx, [ebp-0x398]        ; &刚解析的 CUserInfo
0x4629AF  8D7714          lea  esi, [edi+0x14]         ; ★ CNUser 持久 CUserInfo（+0x14）
0x4629B2  51              push ecx
0x4629B3  8BCE            mov  ecx, esi
0x4629B5  E896320000      call 0x465C50                ; ★ CUserInfo operator=（整份拷贝）
```

`0x465C50` 反编译（`ev_fc6c...`）确认是**逐字段 copy assignment**，其中装备数据正好是 26 槽：

- `+0x20` 起 **26 × 8B** 数组：`(itemId, flags>>1)`（`0x465C50` 里 `do 26 { *puVar3 = ...; puVar3[1]=...; puVar3+=2 }`）；
- `+0xF0` 起 26 × 4B（clearAvatarItemId）；
- `+0x158` 起 26 × 4B（flags&1）；
- 其余字段一直拷到 `+0x273`。

noti2 handler 里写这 3 个数组的地方（解析装备段）：

```
0x462039  E8627DAE00      call 0xf49da0          ; 读 u8 数量
0x462082  ...             读 u8 slot / u32 itemId / u8 flags / u32 clearAvatar / u32 enchant
0x4620D8  8994CD88FCFFFF  mov dword ptr [ebp+ecx*8-0x378], edx      ; slot.itemId  → struct+0x20
0x4620E6  8994CD8CFCFFFF  mov dword ptr [ebp+ecx*8-0x374], edx      ; slot.flags>>1→ struct+0x24
0x4620ED  89848DC0FDFFFF  mov dword ptr [ebp+ecx*4-0x240], eax      ; flags&1     → struct+0x158
0x4620FE  89848D58FDFFFF  mov dword ptr [ebp+ecx*4-0x2a8], eax      ; clearAvatar → struct+0xF0
```

构造 `[ebp-0x398]` 的 `0x40A900` 会先把 26×8B 数组清零（`0x40A94E lea eax,[esi+0x20]; mov ecx,0x1a; … 0x40A971 jne`），与"26 槽"完全对上。

### 4.3 套用到可绘制 actor（关键门控在这）

```
0x4629D9  8BB7E8020000    mov  esi, dword ptr [edi+0x2e8]  ; ★ CNUser+0x2E8 = 可绘制 actor
0x4629DF  3BF3            cmp  esi, ebx
0x4629E4  0F841F010000    je   0x462B09                  ; ★ actor==null → 跳过整段
0x4629EA  53              push ebx
0x4629EB  8BCE            mov  ecx, esi
0x4629ED  E8DE070D00      call 0x5331d0
0x4629F4  8D8568FCFFFF    lea  eax, [ebp-0x398]             ; &CUserInfo（26 槽装备数组）
0x4629FA  50              push eax
0x4629FB  8BCE            mov  ecx, esi
0x4629FD  FF92B8060000    call dword ptr [edx+0x6b8]        ; ★ actor->vtable[0x6B8](&CUserInfo) = 套用外观
```

**结论**：装备段不是"只在创建时应用"（原假设 A 的字面版被否证：每帧都会拷贝+尝试套用）；但套用**依赖 actor 已存在**。这正好留下"重选后 actor 生命周期/时序"这个缺口。

### 4.4 cmd7 handler（`0x41CBB0`）线索（不完整）

反编译只得到前半段：`if (param_2 != 0) { call 0x1EE0A44（VM）; 复位 [0x1AB0884] 混淆计数; [0x1AB07BC]=0; … }`，后半段被 Ghidra 判为坏指令截断（原函数边界被 VMP/跳转打散）。**没有**观察到"清空 `[CNUser+0x2E8]`/装备数组"的直接写入；全 .text 里写 `+0x2E8` 的点集中在 `0x4D4C67/0x4D4C91/0x4D4CB8/0x4D4CDD/0x4D4CFF` 与 `0x4D48FD/0x4D4921/0x4D4931/0x4D493D/0x4D4BC3/0x4D4C57` 一带（未逐函数确认语义），这是下一步最值得补的静态点。

---

## 5. 证据 D：数据层（`items.db` 只读副本解码；role 24）

把 `items.db`+`-wal`+`-shm` 复制到 `%TEMP%` 后用 sqlite 只读打开；BLOB = `u32 raw_len + zlib(61B/槽)`（`items.py L96-113`），逐槽解出非空项：

| 容器 | 非空槽（slot=item_id） |
|---|---|
| inventory（主背包，249 槽） | 3=10000, 4=12000, 5=14000, 6=18000, 7=16000, 8=22001, 41=20001, 42=24001, 43=27600, 44=27001, 45=2680329, 46=2680328, 47=2680314, 48=2680313 |
| equipslot（身上，23 槽） | 0=2684078, 1=39400, 2=39800, 3=2684603, 4=41000, 5=41800, 6=40200, 7=2684857, 8=42200, 9=27000, **11=10000, 12=14000, 13=12000, 14=18000, 15=16000, 16=20001, 17=22001, 18=24001** |
| avatar（装扮栏，40 槽） | 21=40600, 26=2684603 |

**判据**：`10000/12000/14000/18000/16000/20001/22001/24001` 这 8 个 itemId **同时存在于背包与 equipslot**；装扮 `2684603` 同时存在于 equipslot slot3 与 avatar slot26。**lead 说的"同一 itemId 两处都有"被数据实证**。历史原因与 A-3/A-4 的"拥有/穿戴分离、两处都保留"一致（见 `05-分析成果\noti2分发与自角色_实证_20261114.md` §13.1、`_tmp\blocker-B-data.md` §0）。

另两点数据事实：

1. `worn()` 只发 slot ≤ `N2_EQUIP_MAXSLOT`（默认 10，`game.py L885-888`），所以 noti2 装备段只有 10 行（0–9）；equipslot 11–18 的装备**永远不在 noti2 装备段里**，这与真服 209 帧只出现 slot 0–10 一致（`_tmp\op2-decode.md`），不是本次回退的差异。
2. 当前 `move_item` 的装扮重定向：只在 `src_type==3` 且 equipslot 同槽为空时才改到 avatar（`items.py L937-949`）；`src_type==1 → dst 3` 不再重定向（L943-949 注释），所以从装扮栏"穿"会**移动**（不是复制）到 equipslot；DB 里的重复属于旧数据。

---

## 6. 假设 A/B/C 逐条判据（结论汇总）

| 假设 | 判据 / 证据 | 判定 | 置信度 |
|---|---|---|---|
| **A. 只在实体创建那一刻应用装备段** | 原字面版**不成立**：apply 段（`0x4629B5` 拷贝 + `0x4629FD` actor 套用）在每帧 subtype0 都执行，与 `0x444820` 无关。但 **A 的"实体生命周期/时序"变体成立**：自我实体只在 `[CNUser+0x2E8]==0` 时创建（`0x461EE3/0x461EE9/0x461EF6`），而套用又要求 `[CNUser+0x2E8]!=0`（`0x4629DF/0x4629E4`）——重选后这两个门控的组合状态与登录不同，就足以让"数据发了但没落到 actor"。 | **变体成立（最可能根因）** | 中 |
| **B. 重选后重新拉列表覆盖本地穿戴态（因 DB 重复）** | 前提**成立**：DB 重复已实测（§5）；重选时 type=0（17 行/460B）与 type=1（10 行/618B）确实重发（L160896/160897）。但"覆盖穿戴数组"的**机制没有证据**：noti13 handler 是另一支（`0x444D30`），静态里写 26 槽装备数组的只有 noti2 路径（`0x4620D8/0x4620E6/0x4620ED/0x4620FE`），没看到列表 handler 写 `[CNUser+0x14]`。弱化版（客户端按物品对象重建、重复 id 让"已穿"显得在背包）保留为次因。 | **前提成立，机制未证实（次因）** | 低→中 |
| **C. 重选时缺某个"重新应用/重置用户"的包** | 真服同 socket 重选批与首登批**结构+长度相同**（bicap4 行 69–101 vs 16–48：op13 174/18/20/18、subtype0 159/157/173/273/128、subtype1 173、op19 70、op136 15 全一致；无 op3/op24 等重置包）；我们重选批也重发了 `own-character-noti2 equips=10`（L160900）。→"缺一个重新应用包"在登录批层面**否证**。 | **否证** | 高 |
| **D. 其它** | 组合因素：①A 的时序变体；②B 的弱化数据因素；③探针干扰（EQUIP_REPLAY 每次进世界伪造穿戴，L161181–161183；worn_avatar 探针）。cmd7/世界 teardown 的完整语义未反编译出来（§4.4），是剩余最大未知。 | 待实验 | — |

**为什么"重选回退"只可能落在客户端状态**：同一份 DB、同一套包在首登与重选时内容相同（§2.1 vs §2.2；§3 真服同构），差异只在"客户端进程内状态"（per-uid CNUser/actor、物品容器、cmd7 teardown 后的重建）。→ 排序：**A 时序变体（中） > B 弱化版（低-中） > C（已否证）**。

---

## 7. 最小可验证实验清单（每条：改什么 / 期望 / 判据 / 回退）

> 原则：一次只动一处；全部可回退；E4 是唯一能给出"确定判据"的实验（只读 Frida，不改内存）。
> 当前服务端/客户端都被停着（lead 停的）；我没有启动它们。

### E0（前置：清掉干扰，0 代码）
- **改什么**：把 `02-模拟服务端\_probe\equip_replay.txt`、`worn_avatar.txt` 临时改名（例如 `.off-20261115`）；重启服务端时**不要**带 `LATE_EQUIP_REFRESH=1`（默认 1，显式设 `LATE_EQUIP_REFRESH=0`）。
- **期望**：每次进世界只剩 1 条全量自身实体（选角批内那条）；EQUIP_REPLAY 三行消失。
- **判据**：`game.log` 无 `EQUIP_REPLAY`、无第二条 `equip-changed-noti2 full`；重选回退若**消失** → 是探针/延迟补发包造成；若**仍在** → 进入 E1。
- **回退**：把两个文件改回原名；去掉 `LATE_EQUIP_REFRESH=0`。

### E1（数据：把"重复 id"清掉）
- **改什么**：先备份 `items.db`，然后把背包里与 equipslot 11–18 重复的 8 件（itemId `10000/12000/14000/18000/16000/20001/22001/24001`，背包槽 3–8、41–42）清空（或移到一个不发送的仓库槽）；**只动数据，不改代码**。
- **期望**：重选批的 type=0 变成 9 行（14−8+3 货币=9）左右；穿戴不再"同时在背包"。
- **判据**：重选后 appearance 若**恢复**（或"回退"表现改变）→ B/重复数据是主因（至少是触发条件）；若**完全不变** → B 基本被否证。
- **回退**：恢复备份 `items.db`（或把 8 行原样写回）。

### E2（时序：重选后延迟重发全量自身实体）
- **改什么**：`dungeon_mode.txt` 里加一个一次性实验开关（或临时改 `game.py` 一处）：在**重选**路径（`roster_replied==True` 的 cmd4 分支）的 `enter-world` 之后，用 threading.Timer 在 **+1.0s / +3.0s** 各补发一次 `_refresh_own_equips('reselect-late', rows=None)`（全量，`equips=10`）。
- **期望**：如果"回退"是 actor 生命周期时序造成的，延迟包到达时 actor 已存在 → 模型恢复。
- **判据**：日志出现 `equip-changed-noti2 full rows=10 (reselect-late)`；画面在 +1s/+3s 后是否变正确。**变正确 → A 变体确认**；始终不正确 → 不是简单时序。
- **回退**：删掉 timer 三行即可（不落库、不影响协议）。

### E3（列表 vs 实体：重选时停发 type=0/type=1）
- **改什么**：`AVATAR_LIST_EVERY=0`（已有开关，重选不再发 type=1），再加一次性开关让**重选的第 2 次及以后**跳过 `_send_login_item_lists()` 里的 type=0（只在首登发）。
- **期望**：若"回退"是 noti13 列表重放/重复物品触发，跳过列表后穿戴应保留（代价：背包页可能显示旧内容，仅实验）。
- **判据**：重选后外观是否保留。**保留 → B 被证实（列表路径）**；仍回退 → B 弱化版也不成立。
- **回退**：恢复开关默认值（`AVATAR_LIST_EVERY` 去掉、跳过逻辑用环境变量包住）。

### E4（决定性：客户端运行期只读 Frida；需要 lead 允许开客户端）
- **改什么**：用既有的 `tools\fr_noti2_v2.py` 思路扩展（只读 Interceptor，不改内存），hook：
  - `0x461EB2`（self 判定）、`0x461EE3`（`[CNUser+0x2e8]` 门控）、`0x461EF6` 前一条（`0x461EE9` 是否跳）、`0x444820`（实体创建）；
  - `0x4629B5`（`0x465C50` CUserInfo 整份拷贝的入参）、`0x4629D9`（actor 指针）、`0x4629DF/0x4629E4`（是否 je 跳过）、`0x4629FD`（actor 套用）。
- **同时 dump**（只读）：`CNUser+0x14` 的 `+0x20` 起 26×8B 数组、`CNUser+0x14+0xF0/+0x158`、`CNUser+0x2E8`（actor 指针）。
- **期望/判据**（一次登录 + 一次 cmd7→cmd4 重选，按时间打标签）：
  1. 重选后 `0x444820` **仍被调用**且 `0x4629FD` 被调到、26 槽数组 == 服务端发的 10 行 → 数据链没问题，问题在 actor 建好后的渲染快照（换方向查 actor 创建函数，`0x4D48FD..0x4D4CFF` 一带写 `+0x2E8` 的函数）。
  2. 重选后 `0x444820` **没被调用**，且 `0x4629E4` 的 `je` 被跳（actor 为空）→ **A 变体确认**（套用被门控丢掉）。
  3. 重选后 `0x4629B5` 拷进 `CNUser+0x14+0x20` 的数组与服务端发的不一致（例如为 0/少行）→ 有别的写入者，转查 noti13/容器重建（B）。
- **回退**：只读 hook，`sess.detach()` 即恢复；不需要改任何文件（脚本可走 `-c`/stdin 或临时目录）。

### E5（对照：0x0b 老 workaround 是否仍能"救"）
- **改什么**：`WORN_LIST_EVERY=1` + `WORN13=1` + `WORN_IMMEDIATE=1`（历史 §11 的配置，每入口重发 0x0b 身上表）。
- **期望**：若 0x0b 能让重选后穿戴保留 → 说明客户端的"穿戴持久化"确实走**容器/物品**路径而非 noti2 装备数组这条路（对定位"客户端把穿戴存哪"很有价值）。
- **判据**：重选后外观是否保留；副作用：账号金库会被镜像污染（历史已证），实验后必须回滚。
- **回退**：去掉 `WORN_LIST_EVERY=1`，重启；金库污染需回滚 DB 或换新副本。

### E6（身份一致性小检查）
- **改什么**：不改；用日志/抓包确认重选前后 `select-character` 回包 uniqueId=24（L160893）与 noti2 的 uid=24 一致；E4 的 `cmp_self` 输出在首登/重选两次都应为命中（相等）。
- **判据**：若重选时 `cmp_self` 不再命中（esi≠uid）→ 根因是客户端"自我 id"状态；命中 → 排除。

---

## 8. 还缺的证据 / 不确定的地方（不装懂）

1. **客户端运行期重选的调用序列**（E4 能一次补齐）：本轮按任务要求没开客户端，因此"重选后 actor 到底是空、还是旧/新对象"目前只能从静态门控推断，置信度中。
2. **cmd7 handler / 世界 teardown 的完整语义**：`0x41CBB0` 反编译被截断，未找到"清空 `[CNUser+0x2E8]` 或装备数组"的直接证据；写 `+0x2E8` 的 `0x4D48FD..0x4D4CFF` 一带未逐函数确认。
3. **真服客户端重选后的运行时行为**无法观察（本机只有真服抓包存量）。
4. **`items.db` 重复的来历/时间线**没有查（A-4 的"两处都保留"是文档记录，但当前这 8 件装备的重复是否来自更早的迁移尚未逐备份对比）。
5. **`_probe/equip_replay.txt` 是否真的不影响外观**：历史 A-1 结论是"被客户端忽略"，但那是 13:2x 的数据；本轮建议先关掉再下结论（E0）。
6. 本报告里"登录时外观正确"来自 lead/用户描述，本轮没有复现观察。

---

## 9. 复现与证据定位（全部只读）

- 服务端日志：`02-模拟服务端\logs\game.log`
  - 首登批：L159716–L159721；延迟全量：L159959；重选批：L160885–L160905；重选后的延迟全量：L161148；EQUIP_REPLAY：L161181–L161183。
- 真服抓包：`tools\bicap4.jsonl`（同 socket `s=7428`，首登批行 16–48，cmd7 应答行 69，第二进世界批行 70–101）。
- 服务端代码：`02-模拟服务端\dnf\game.py`
  - `worn()` 的 slot≤10 过滤 L872-889；`_late_equip_refresh` L3089-3100；`_replay_equip_display` L3102-3153；`_refresh_own_equips` L3155-3251（delta 分支 L3173-3184、全量 L3185+、compact L3248）；`_send_login_item_lists` L6025-6212（type=1 分支 L6044-6069、0x0b L6139+）；延迟线程 L6846-6848；EQUIP_REPLAY 线程 L6850-6855。
- 数据层：`02-模拟服务端\dnf\items.py` L96-113（BLOB）、L857-913（worn_rows/worn_item_rows/avatar_rows）、L915-1005（move_item）。
- 客户端静态：见 §4 的地址与 REA Evidence ID；完整函数伪代码在 `%TEMP%` 的 REA 证据里（`ev_fc6c…` 是 CUserInfo copy assignment，最关键）。
- 历史旁证：`05-分析成果\noti2分发与自角色_实证_20261114.md` §12–§13（装备段字节对齐 209/209、四轮实验、§13.2.3"只在实体首次创建时套用"的旧判断）、`_tmp\proto-align-report.md`（zlib level 0、尾部 77B、delta 改动）、`_tmp\op2-decode.md`（真服 subtype0 布局/209 帧）、`_tmp\blocker-B-data.md`（登录物品链/容器对照）。
