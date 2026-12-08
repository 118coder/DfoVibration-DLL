# ============================================================
# S4A21 R2 - inline hook 桩 (GNU as / clang 集成汇编, i686, Intel 语法)
# ------------------------------------------------------------
# 栈布局(进入任一枚举桩时, 未 push 前):
#   [esp+0]=retaddr [esp+4]=a1 [esp+8]=a2 [esp+0xC]=a3 [esp+0x10]=a4
# pushad 后: [esp+0]=EDI [4]=ESI [8]=EBP [12]=原ESP [16]=EBX
#            [20]=EDX [24]=ECX [28]=EAX [32]=retaddr [36]=a1 ...
# 再 pushfd: [esp+0]=EFLAGS, 其余整体 +4:
#            [28]=原ECX(this) [32]=原EAX [36]=retaddr
#            [40]=a1 [44]=a2 [48]=a3 [52]=a4
# ★ [esp+28] 才是原 ECX。改本文件后必须反汇编产物复核取参偏移。
#
# 两类桩:
#   PEEK  —— 看一眼就走: 保存现场 -> 调 C 侧分发(只入环/记账) -> 还原
#            -> 跳该探针的 trampoline(原指令 + 跳回 hook_len 之后)。
#   REPL  —— 整函数替换: 桩自己经 trampoline 调原函数, 拿到返回值后
#            再分发, 最后把原返回值交还调用者(ret), 不再跳 trampoline。
# ============================================================
.intel_syntax noprefix
.code32
.text

.extern _vib_dispatch_hit
.extern _vib_dispatch_back
.extern _vib_dispatch_die
.extern _vib_dispatch_rank
.extern _vib_dispatch_hp
.extern _vib_dispatch_move
.extern _vib_dispatch_startmap
.extern _vib_dispatch_shake
.extern _vib_dispatch_dstr
.extern _vib_dispatch_font
.extern _g_tramp

# ------------------------------------------------------------
# 0  hit   thiscall(ecx=rec, [esp+4]=nameObj, +8=dmgLo, +0xC=dmgHi, +0x10=ts)
#          -> vib_dispatch_hit(rec, nameObj, dmgLo, dmgHi, ts)  cdecl
# ------------------------------------------------------------
.globl _vib_pstub_hit
_vib_pstub_hit:
    pushad
    pushfd
    mov eax, [esp+52]           # a4 = ts
    mov ebx, [esp+48]           # a3 = dmgHi
    mov ecx, [esp+44]           # a2 = dmgLo
    mov edx, [esp+40]           # a1 = nameObj
    mov esi, [esp+28]           # this = 原 ECX = rec
    push eax
    push ebx
    push ecx
    push edx
    push esi
    call _vib_dispatch_hit
    add esp, 20
    popfd
    popad
    jmp dword ptr [_g_tramp + 0]

# ------------------------------------------------------------
# 1  back  cdecl(actor) -> bool
#          PEEK(与成功基线 round2/round3 一致): 看一眼就走。
#          ★ 绝不在桩里"替它执行": 该函数内部读 [ebp+8] 取栈参,
#            桩若带着 pushad/pushfd 的偏移去 call trampoline, [ebp+8] 会
#            读到保存的 EFLAGS(实测 0x00200206)当指针解引用 → 进图攻击必崩。
#          PEEK 模式先 popad 还原栈再跳 trampoline, 原函数看到的是原始帧。
# ------------------------------------------------------------
.globl _vib_pstub_back
_vib_pstub_back:
    pushad
    pushfd
    mov eax, [esp+40]           # a1 = actor(栈参)
    push eax
    call _vib_dispatch_back
    add esp, 4
    popfd
    popad
    jmp dword ptr [_g_tramp + 4]

# ------------------------------------------------------------
# 2  die   NOTI 0x26 handler, 无参 -> vib_dispatch_die()
# ------------------------------------------------------------
.globl _vib_pstub_die
_vib_pstub_die:
    pushad
    pushfd
    call _vib_dispatch_die
    popfd
    popad
    jmp dword ptr [_g_tramp + 8]

# ------------------------------------------------------------
# 3  rank  NOTI 0x22 handler, 无参 -> vib_dispatch_rank()
# ------------------------------------------------------------
.globl _vib_pstub_rank
_vib_pstub_rank:
    pushad
    pushfd
    call _vib_dispatch_rank
    popfd
    popad
    jmp dword ptr [_g_tramp + 12]

# ------------------------------------------------------------
# 4  hp    NOTI 0x88 handler, 无参 -> vib_dispatch_hp()
# ------------------------------------------------------------
.globl _vib_pstub_hp
_vib_pstub_hp:
    pushad
    pushfd
    call _vib_dispatch_hp
    popfd
    popad
    jmp dword ptr [_g_tramp + 16]

# ------------------------------------------------------------
# 5  move  NOTI 0x16 handler, 无参 -> vib_dispatch_move()
# ------------------------------------------------------------
.globl _vib_pstub_move
_vib_pstub_move:
    pushad
    pushfd
    call _vib_dispatch_move
    popfd
    popad
    jmp dword ptr [_g_tramp + 20]

# ------------------------------------------------------------
# 6  startmap  NOTI 0x1D handler, 无参 -> vib_dispatch_startmap()
# ------------------------------------------------------------
.globl _vib_pstub_startmap
_vib_pstub_startmap:
    pushad
    pushfd
    call _vib_dispatch_startmap
    popfd
    popad
    jmp dword ptr [_g_tramp + 24]

# ------------------------------------------------------------
# 7  shake  thiscall(ecx=cam) + 10 个栈参, ret 0x28
#           实参表(0x0198F580 函数体逐条反汇编确认):
#             a1  [ebp+8]    float  强度
#             a2  [ebp+0xC]  int    时长 ms   -> 写 [cam+0x79C]
#             a3  [ebp+0x10] int    优先级    -> 写 [cam+0x7A0]
#             a7  [ebp+0x20] byte   叠加/替换模式
#             a8  [ebp+0x24] byte   使能(0 = 关闭震屏, 原函数直接 return)
#             a10 [ebp+0x2C] float  幅度系数 -> 最终幅度 = a10 * a1 写 [cam+0x798]
#           PEEK: 只读参数, popad 还原现场后跳 trampoline 让原函数照常执行
#           pushad(32)+pushfd(4)=36 字节偏移 => 参数在 [esp+40] 起
# ------------------------------------------------------------
.globl _vib_pstub_shake
_vib_pstub_shake:
    pushad
    pushfd
    # pushad 块内偏移(再+4 是 pushfd): EDI+4/ESI+8/EBP+12/ESP+16/EBX+20/EDX+24/ECX+28/EAX+32
    # 栈参: [esp+40]=a1 [44]=a2 [48]=a3 ... [64]=a7 [68]=a8 [72]=a9 [76]=a10
    mov eax, [esp+48]           # a3 = 优先级
    mov ebx, [esp+44]           # a2 = 时长 ms
    mov ecx, [esp+40]           # a1 = 强度(float 位模式)
    mov edx, [esp+36]           # 调用者返回地址(用于按 90JP 的办法归类震屏来源)
    movzx esi, byte ptr [esp+68]  # a8 = 使能(低字节)
    mov edi, [esp+76]           # a10 = 幅度系数(float 位模式)
    push dword ptr [esp+28]     # cam = 原 ECX(相机对象)
    push edx                    # retaddr
    push edi                    # fscale (a10)
    push esi                    # enable (a8)
    push eax                    # prio   (a3)
    push ebx                    # dur_ms (a2)
    push ecx                    # strength (a1)
    call _vib_dispatch_shake
    add esp, 28
    popfd
    popad
    jmp dword ptr [_g_tramp + 28]

# ------------------------------------------------------------
# 8  dstr  cdecl(enc, charset) -> void*, ret 无立即数
#          REPL: 参数原样交给 C 侧(它经 trampoline 跑原函数并返回结果)
#          ★ cdecl: 最后一个 push 才是 arg1 -> 先压 charset, 再压 enc
# ------------------------------------------------------------
.globl _vib_pstub_dstr
_vib_pstub_dstr:
    mov eax, [esp+8]            # charset
    mov edx, [esp+4]            # enc
    push eax                    # arg2 = charset
    push edx                    # arg1 = enc
    call _vib_dispatch_dstr
    add esp, 8
    ret

# ------------------------------------------------------------
# 9  font  cdecl 8 栈参, 类型标志位在第 5 个 ([esp+0x14])
#          vib_dispatch_font(bits, retaddr)  cdecl
#          PEEK: 只读参数, 还原现场后跳 trampoline
# ------------------------------------------------------------
.globl _vib_pstub_font
_vib_pstub_font:
    pushad
    pushfd
    # pushad(32)+pushfd(4)=36: [esp+36]=ret [40]=a1 [44]=a2 [48]=a3 [52]=a4 [56]=a5
    mov eax, [esp+56]           # a5 = 类型标志位
    mov edx, [esp+36]           # 调用者返回地址(来源归因)
    push edx
    push eax
    call _vib_dispatch_font
    add esp, 8
    popfd
    popad
    jmp dword ptr [_g_tramp + 36]

.end
