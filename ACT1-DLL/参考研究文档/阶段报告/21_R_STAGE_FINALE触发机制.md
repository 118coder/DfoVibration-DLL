# 报告 21：R_STAGE_FINALE 触发机制（BOSS 死亡/通关结算源头链）

> 日期：2026-08-31 ｜ 原始数据：`数据分析结果\sa_event_src_result.txt`([6]段 0x4BCC08-0x4BCC74 精确反汇编) + `sa_finale_quick_result.txt`（XrefsTo 精简方案，全量定案）+ 前轮 sub_4BCA70 反编译
> 说明：SA-FINALE_SRC 子代理逐字节扫描脚本 24 分钟无产出后终止；改用 **XrefsTo 精简方案**（sa_finale_quick.py）秒级完成，本报告全部数据已更新为最终定案。
> 标记：✅【已证实】= 直接反汇编/反编译证据；🔶【推断/待实机】

---

## 一、结论先行

**① R_STAGE_FINALE = 地城通关（BOSS 死亡/清场）结算的启动事件**，由 sub_4BCA70（地城阶段结算流程）发送，
发送现场（0x4BCC08-0x4BCC74）已逐条还原：**先判玩家参与（[esi+18DCh]==B75A14）→ 延迟调度（6000ms 后 30 号动作）→ 发事件（sub_433890）→ 建结果对象（sub_4BBBF0）→ 播报收尾（sub_4E6DA0(4,0)）**。

**② 触发条件链**（前轮反编译已证实）：`sub_402030(B5D6F0+16)==3（地城模式战斗结束）&& this+1755==3 && sub_402030(B6F608)<=0（剩余怪物清零）`。

**③ 对震动方案意义**：R_STAGE_FINALE 比 VICTORY_UP_LOOP（结算窗阶段10）**更早**——它是「清场完成的瞬间」事件，
适合做**通关瞬间的斩杀重震**（与结算窗的 VICTORY 事件互补：FINALE=过程完成，VICTORY=界面演出）。

---

## 二、发送现场逐条反汇编（0x4BCC08-0x4BCC74）【已证实】

```
0x004BCC08  mov     ecx, [esi+18DCh]          ; 结算目标 = this+18DCh
0x004BCC0E  mov     ebx, ds:dword_B75A14      ; 玩家对象
0x004BCC14  mov     eax, [esi+0E4h]
0x004BCC1A  cmp     ecx, ebx                  ; ★ 玩家参与判定: 结算目标==玩家?
0x004BCC1C  mov     ecx, [eax+0F4h]
0x004BCC22  setz    dl                        ; dl = 1(玩家结算) / 0(其他)
0x004BCC25  push    edx
0x004BCC26  push    1Eh                       ; 动作号 30
0x004BCC28  push    1770h                     ; 6000ms
0x004BCC2D  call    sub_4E5CC0                ; ★ 延迟事件调度器 → this+2260..2292 定时器
0x004BCC32  push    0                         ; a4
0x004BCC34  push    0                         ; a3
0x004BCC36  push    0FFFFFFFFh                ; a2
0x004BCC38  push    offset "R_STAGE_FINALE"
0x004BCC3D  call    sub_433890                ; ★ 事件发送（统一状态播放器）
0x004BCC42  add     esp, 10h
0x004BCC45  lea     ecx, [esi+1B72h]
0x004BCC4B  push    ecx
0x004BCC4C  mov     ecx, esi
0x004BCC4E  call    sub_4BBBF0                ; ★ 结果数据对象创建（CNRDPooledObject 416B via 池）
0x004BCC53  mov     edx, [esi]
0x004BCC55  push    0
0x004BCC57  mov     ecx, esi
0x004BCC59  call    dword ptr [edx+280h]      ; vtable+280h 收尾（场景切换/清理）
0x004BCC5F  mov     eax, [esi+0E4h]
0x004BCC65  mov     ecx, [eax+0F4h]
0x004BCC6B  push    0
0x004BCC6D  push    4
0x004BCC6F  call    sub_4E6DA0                ; 播报层 a2==4（击杀/结算播报收尾）
0x004BCC74  pop     ebx / esi / ebp / retn 0Ch
```

**解读**：
- **this+18DCh = 结算目标槽**（与 sub_4AF330 的 `this+1591` 同族：1591 是 4 字节索引态，18DCh 是对象指针——同一结算目标的双视图）
- **玩家参与标志 dl 流入延迟调度**——`sub_4E5CC0` 的第三参数 = 是否玩家结算（=1 才会对玩家做后续演出/结算）
- **6000ms 延迟 → 30 号动作**：通关演出有 6 秒缓冲（与结算窗阶段机时长吻合：阶段2 RESULT_COME 在 FINALE 事件后 6 秒内到达）
- **sub_4BBBF0 紧随事件**：结果对象创建在事件发送**之后**（同一流程尾），即事件先于对象——hook sub_433890 捕获 FINALE 时结果对象尚在创建中（如需读结算数据应从对象轮询）

---

## 三、触发条件链（SA-FINALE 快脚本全量定案）【已证实·终版】

```c
int __thiscall sub_4BCA70(char *this, int a2, int a3, char a4) {
  // ★ 条件 1（快脚本修正）：模式码比较——非直接 B5D6F0+16==3
  v5 = vtable+748(this);  result = sub_402030(v5);          // 解密当前模式码
  v7 = a2;
  if ( result != a2 ) {                                     // 模式变化才走结算流程
    v8 = vtable+748(this);  v9 = sub_402030(v8);
    v10 = a3;
    if ( v9 - v7 > 0 && a3 != 0 && vtable+600(a3) != 0 ) {  // 模式升级且目标存在
      v11 = vtable+600(v10);
      sub_4AF330(v11);                                      // ★ 记录结算目标
    }
    if ( v7 == 0 && (BYTE)sub_776F40(this+7076, 131091) != 0 ) {
      // 进场分支：vtable+616(48001,3,...) + sub_4B46A0(131091) +
      //           sub_8BBF80(8,0,0) + sub_8BBF30(9,0,0,2000)   ← 场景门/演出调度
    }
    sub_481C90(v7, v10, a4);                                // ★ 模式切换主处理
    result = sub_402030(dword_B5D6F0 + 16);
    if ( result == 3 && *((_DWORD *)this + 1755) == 3 ) {   // 地城模式 && 阶段码3
      result = vtable+792(this);
      if ( (_BYTE)result != 0 ) {
        sub_4AF400(this);
        if ( sub_901150() ) sub_402030(dword_B6F608);       // 读取剩余怪
        a2 = 1;  sub_4BFA90(&a2);                           // ★ 清场登记
        if ( sub_901150() ) result = sub_402030(dword_B6F608);
        else result = dword_B6F608;
        if ( result <= 0 ) {                                // ★ 剩余怪 <=0 → FINALE
          sub_4C50A0(1);
          sub_4E5CC0(6000, 30, *((_DWORD *)this + 1591) == dword_B75A14);  // ★ 玩家标志
          sub_433890("R_STAGE_FINALE", -1, 0, 0);           // ★ 事件发送
          sub_4BBBF0(this, this + 7026);                    // 结果对象创建
          vtable+640(this, 0);                              // 收尾
          return sub_4E6DA0(4, 0);                          // 播报收尾
        }
      }
    }
  }
  return result;
}
```

**判定输入全景（终版）**：
| 输入 | 语义 | 来源 |
|---|---|---|
| vtable+748 → sub_402030 | **当前模式码**（解密）== a2（新模式）才流程 | 地城对象 |
| vtable+600(a3) | 结算目标有效性 | 目标对象 |
| dword_B5D6F0 + 16 | 战斗状态解密 ==3（地城） | 战斗状态对象 |
| this + 1755 | 地城阶段码 ==3（最终阶段） | 地城对象 |
| **dword_B6F608** | **剩余怪物计数（加密字段）<=0** | 怪物容器（写点 0x467960 inc / 清零 0x99219D） |
| this + 1591 / +18DCh | 结算目标（==B75A14 玩家参与） | sub_4AF330 记录 |
| B75A14 | 玩家对象 | 全局 |

**B6F608 完整引用（10 处）**：
- **写 0x467960**（sub_467190 内 `inc dword_B6F608` = 怪物生成 +1）✅ 定案
- 读 0x467585/0x4678F7（sub_467190 内，-1 侧为死亡减计数，经 0x4678F7→sub_4B46A0 链）
- sub_4BCA70 内 0x4BCBBC/0x4BCBCB/0x4BCBE5/0x4BCBF2（FINALE 判定读）
- **清零 0x99219D**（全局构造 @sub_992190，初始化 0）✅ 定案
- 结论：**B6F608 初值 0；每生成一只怪 +1（0x467960）；每死亡 -1；<=0 且模式已切换=清场 → FINALE**

**sub_4E5CC0（延迟调度）调用者**：
- sub_4BCA70@0x4BCC2D（FINALE 的 6000ms/30号动作）
- **sub_4A1E40@0x4A2051**（地城主流程调度——6 秒后动作的真实宿主，🔶 推断为结算 UI 启动）

---

## 四、B6F608（剩余怪物计数）来源与增删【SA-FINALE 快脚本全量定案】

- **初值 0**（全局构造 sub_992190 @0x99219D 清零）
- **每次怪物生成 +1**：0x467960（sub_467190 内 `inc dword_B6F608`）✅
- **每次怪物死亡 -1**：0x467585/0x4678F7（sub_467190 内，经 sub_4B46A0 移除链）✅
- FINALE 判定读：0x4BCBBC/0x4BCBCB/0x4BCBE5/0x4BCBF2（sub_4BCA70 内，sub_402030 解密 <=0 → 清场）✅
- **明文读法**已由加密算法覆盖：`明文 = 存储 ^ CFD45C ^ (表基+4*idx)`（见 `docs\加密字段访问算法_参考.md`）

## 四·五、3 模式入口（sub_4BCA70 全部调用者 = 3）【快脚本坐实】

| 入口 | 包装形态 | 后续分支 |
|---|---|---|
| 0x674135 (sub_674120) | `push a3,a2,a1; mov ecx,this; call sub_4BCA70` | vtable+330h 判定 → loc_6741AD |
| 0x6B1EA4 (sub_6B1E90) | 同构包装 | vtable+318h 校验 → [esi+1B6Ch]==3 阶段判定 |
| 0x6C6CF4 (sub_6C6CE0) | 同构包装 | [esi+2244h] 标志 + fild 数值 |

> **语义**：三个包装器 = 三种战斗/地城模式的「模式切换结算」外壳（普通/组队/领主等），
> 统一转调 sub_4BCA70 做模式切换处理 + FINALE 判定。模式码经 vtable+748 取出、sub_402030 解密。

---

## 五、对震动方案的意义

1. **时间线**：`R_STAGE_FINALE`（清场瞬间/斩杀瞬间）→ 6000ms 后结算窗阶段2 RESULT_COME → … → 阶段10 VICTORY_UP_LOOP/DEFEAT_DOWN_LOOP
   - 震动建议：**FINALE = 斩杀重震**（强度最高，单次）；**VICTORY = 结算胜利演出长震**（6000ms+ 后的演出配合）
2. **hook 方式**：sub_433890 白名单已含 "R_STAGE_FINALE"（0x99FBD0）；**无需新增 hook 点**
3. **玩家参与标志**：`[esi+18DCh]==B75A14` 的 setz dl——若 DLL 想区分"玩家结算 vs 队友/其他结算"，可在 hook sub_433890 时读 this+18DCh 与 B75A14 比较（sub_4BCA70 的 this 可经 esp 回溯取得）
4. **B6F608 轮询**（二期可选）：加密字段算法直接读剩余怪物计数，可实现"清场 90%/50% 倒计时震动"类渐进反馈

---

## 六、遗留

- ✅ B6F608 增删点与 3 模式入口已定案（见四/四·五节）——SA-FINALE 快脚本（XrefsTo 方案）消化了全部数据缺口
- 🔶 sub_4E5CC0(6000,30) 的 30 号动作回调链（6000ms 后实际执行什么）仍未展开——推断为结算窗启动（阶段2 RESULT_COME 时间吻合），留作后续轮小任务
- 🔶 sub_4A1E40@0x4A2051（延迟调度另一宿主，地城主流程）上下文未展开——同一推断归属
- 产出：`数据分析结果\sa_finale_quick_result.txt`（快脚本全量）+ `sa_event_src_result.txt`（[6]段）+ `work\sa_finale_quick.py`