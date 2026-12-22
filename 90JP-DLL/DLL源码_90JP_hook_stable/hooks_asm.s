# ============================================================
# 90JP (ARAD.exe) inline hook stub (GNU as, i686, Intel syntax)
# ------------------------------------------------------------
# 架构承自 90US hooks_asm.s; 每个 stub 保存现场 -> 取参 -> call C 分发
#   -> 还原现场 -> jmp 各自 trampoline。
#
# 栈布局 (pushad + pushfd 之后):
#   [esp+0]    = flags
#   [esp+4..32]= 8 个通用寄存器 (原 EDI 在 +4, 原 EAX 在 +32)
#   [esp+28]   = 原 ECX (= this, thiscall)
#   [esp+36]   = 返回地址
#   [esp+40]   = 第 1 个栈参 ... [esp+60] = 第 6 个栈参
# ============================================================

.intel_syntax noprefix
.code32
.text

.extern _vib_dispatch_common_hit
.extern _vib_dispatch_shake
.extern _vib_dispatch_targetdie
.extern _vib_dispatch_season
.extern _vib_dispatch_camsetter
.extern _vib_dispatch_bosskill
.extern _vib_tramp_0
.extern _vib_tramp_1
.extern _vib_tramp_2
.extern _vib_tramp_3
.extern _vib_tramp_4
.extern _vib_tramp_5
.extern _vib_tramp_6

# ---- stub 0: 飘字创建入口 0x00D84500 (cdecl, 9 栈参) ----
# 取 creator arg1/arg2/arg5/arg6 + retaddr, 交给
#   vib_dispatch_common_hit(obj, a2, a3, a6, retaddr)
# 其中 a6 = creator arg6 = 类型标志位(位掩码, JP 逆向 §50 定案);
# retaddr 用于过滤"玩家自身状态流"(0x01E72AAD)。
.globl _vib_stub_0
_vib_stub_0:
    pushad
    pushfd
    mov ebp, [esp+40]           /* creator arg1 (宿主/管理器单例) */
    mov eax, [esp+44]           /* creator arg2 */
    mov ecx, [esp+56]           /* creator arg5 (伤害数值/计数, 非标志位) */
    mov edx, [esp+60]           /* creator arg6 = 类型标志位 */
    mov ebx, [esp+36]           /* retaddr(归因/过滤用) */
    push ebx                    /* retaddr */
    push edx                    /* a6  */
    push eax                    /* a3  = creator arg2 */
    push ecx                    /* a2  = creator arg5 */
    push ebp                    /* obj = creator arg1 */
    call _vib_dispatch_common_hit
    add esp, 20
    popfd
    popad
    mov eax, _vib_tramp_0
    jmp eax

# ---- stub 1: 怪物死亡上报 0x01E0C570 (thiscall, this = 怪物) ----
.globl _vib_stub_1
_vib_stub_1:
    pushad
    pushfd
    mov eax, [esp+28]           /* this */
    push eax
    call _vib_dispatch_targetdie
    add esp, 4
    popfd
    popad
    mov eax, _vib_tramp_1
    jmp eax

# ---- stub 2: BOSS 击杀震屏 0x01ECC6A0 (thiscall, this = 相机) ----
.globl _vib_stub_2
_vib_stub_2:
    pushad
    pushfd
    mov eax, [esp+28]           /* this */
    mov ecx, [esp+48]           /* arg3 = isSelf/isPlayerKill */
    mov edx, [esp+36]           /* retaddr */
    push edx
    push ecx
    push eax
    call _vib_dispatch_bosskill
    add esp, 12
    popfd
    popad
    mov eax, _vib_tramp_2
    jmp eax

# ---- stub 3: 赛季震屏 setter【函数体】0x01EC95F4 ----
#   ★ 2026-10-27: 探针从入口 0x01EC95E0 移到体内第一条指令 0x01EC95F4。
#   官方 AradSeasonShake.dll 以 20B 补丁占用入口(0x01EC95E0..0x01EC95F3,
#   其 .rdata 描述表实证), 但不碰、不校验函数体。两 hook 地址不重叠:
#   官方先装/后装都不冲突(1306 事故机制性根除); 官方处理函数放行后
#   经其跳板流经 0x01EC95F4, 我们照常观测 —— 不抢位, 只记录它在发。
#   此刻寄存器状态(入口序言已执行): ESI=this(场景), EDI=arg1(振幅),
#   EAX=arg2(时长)。pushad 后: 原 EDI@+4, 原 ESI@+8, 原 EAX@+32。
.globl _vib_stub_3
_vib_stub_3:
    pushad
    pushfd
    mov ebp, [esp+8]            /* this = 原 ESI (场景对象) */
    mov eax, [esp+4]            /* a1 = 原 EDI = 振幅(入口 arg1) */
    mov ecx, [esp+32]           /* a2 = 原 EAX = 时长(入口 arg2) */
    push ecx
    push eax
    push ebp
    call _vib_dispatch_season
    add esp, 12
    popfd
    popad
    /* ★ 体内 hook: EAX(=arg2,0x01EC9600 要存) 与 ECX(=this+0x124,
     *   0x01EC9606 要用) 都是活寄存器, 不能用 mov eax,tramp;jmp eax
     *   (入口桩可这样做是因为入口处 EAX 必死)。push/ret 不触碰任何 GP 寄存器。 */
    push dword ptr [_vib_tramp_3]
    ret

# ---- stub 4: 震屏核心 0x01ECBEE0 (thiscall, this = 相机) ----
#   a1=[esp+4]=强度float位模式, a2=[esp+8]=时间ms -> vib_dispatch_shake(4, a1, a2, ret)
.globl _vib_stub_4
_vib_stub_4:
    pushad
    pushfd
    mov ebp, [esp+40]           /* a1 强度 */
    mov eax, [esp+44]           /* a2 时间 */
    mov ecx, [esp+36]           /* retaddr */
    push ecx
    push eax
    push ebp
    push 4                      /* idx */
    call _vib_dispatch_shake
    add esp, 16
    popfd
    popad
    mov eax, _vib_tramp_4
    jmp eax

# ---- stub 5: 震屏收口 0x01ECD270 (thiscall) -> vib_dispatch_shake(5, a1, a2, ret) ----
.globl _vib_stub_5
_vib_stub_5:
    pushad
    pushfd
    mov ebp, [esp+40]           /* a1 强度 */
    mov eax, [esp+44]           /* a2 时间 */
    mov ecx, [esp+36]           /* retaddr */
    push ecx
    push eax
    push ebp
    push 5                      /* idx */
    call _vib_dispatch_shake
    add esp, 16
    popfd
    popad
    mov eax, _vib_tramp_5
    jmp eax

# ---- stub 6: 相机写 setter 0x01ECC100 (thiscall, this = 相机, 词条震屏) ----
#   a1=[esp+4]=词条标志字节, a2=[esp+8]=强度float位模式
.globl _vib_stub_6
_vib_stub_6:
    pushad
    pushfd
    mov ebp, [esp+28]           /* this */
    mov eax, [esp+40]           /* a1 = 标志 */
    mov ecx, [esp+44]           /* a2 = 强度 */
    push ecx
    push eax
    push ebp
    call _vib_dispatch_camsetter
    add esp, 12
    popfd
    popad
    mov eax, _vib_tramp_6
    jmp eax

.end
