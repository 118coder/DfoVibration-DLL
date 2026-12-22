/* ============================================================
 * 90 系新版 x86 inline hook stub (GNU as, Intel syntax, 经 cpp 预处理)
 * 90JP 对标修补版: 7 个 stub
 *
 * 栈布局(所有 stub): 进入时 [esp0]=ret, [esp0+4]=arg1 ...
 *   pushfd(4)+pushad(32)=36 -> esp=esp0-36
 *   [esp+36]=ret, [esp+40]=arg1, [esp+44]=arg2 ...
 *
 *   ★每次 push 都会让后续 [esp+K] 的 K 失效，所以先全部读到寄存器再压栈。
 * ============================================================ */
#include "vib_90x_addrs.h"

.intel_syntax noprefix
.code32
.text

.extern _vib_dispatch_font_hit
.extern _vib_dispatch_shake
.extern _vib_dispatch_die
.extern _vib_dispatch_walk
.extern _vib_dispatch_season_shake
.extern _vib_dispatch_shake_screen
.extern _vib_dispatch_cam_setter
.extern _g_vibFontRet

.extern _vib_tramp_0
.extern _vib_tramp_1
.extern _vib_tramp_2
.extern _vib_tramp_3
.extern _vib_tramp_4
.extern _vib_tramp_5
.extern _vib_tramp_6

#define ARGOFF (60 + 4*VX_ARG_SHIFT)

/* ---- stub 0: 伤害飘字 (90JP idx4) ----
 * 90CNX: arg5=[ebp+0x18]=creator arg6=类型位; 95CN: arg6=[ebp+0x1C]
 * cdecl 7 参: (obj, a2..a6, type); 额外把 retaddr 写全局供自身状态流过滤。 */
.globl _vib_stub_0
_vib_stub_0:
    pushfd
    pushad
    mov eax, [esp + 36]          /* 返回地址 */
    mov dword ptr [_g_vibFontRet], eax
    push 0                       /* type */
    mov eax, [esp + ARGOFF]      /* 类型位(a6) */
    push eax
    mov eax, [esp + ARGOFF]      /* a5 */
    push eax
    mov eax, [esp + ARGOFF]      /* a4 */
    push eax
    mov eax, [esp + ARGOFF]      /* a3 */
    push eax
    mov eax, [esp + ARGOFF]      /* a2 */
    push eax
    push ecx                     /* this */
    call _vib_dispatch_font_hit
    add esp, 28
    popad
    popfd
    jmp dword ptr [_vib_tramp_0]

/* ---- stub 1: 相机震动汇聚 (Camera.Event 控制输出) ---- */
.globl _vib_stub_1
_vib_stub_1:
    pushfd
    pushad
    mov ebx, [esp + 36]          /* 返回地址 */
    mov esi, [esp + 40]          /* arg1 = 强度(float bits) */
    mov edi, [esp + 44]          /* arg2 = 时长 ms */
    movzx eax, byte ptr [esp + 68] /* a8 */
    movzx edx, byte ptr [esp + 64] /* a7 */
    movzx ebp, byte ptr [esp + 76] /* a10 low byte */
    push ebp
    push edx
    push eax
    push ebx
    push edi
    push esi
    push ecx                     /* this */
    call _vib_dispatch_shake
    add esp, 28
    popad
    popfd
    jmp dword ptr [_vib_tramp_1]

/* ---- stub 2: 怪物死亡（通知 0x26 handler） ---- */
.globl _vib_stub_2
_vib_stub_2:
    pushfd
    pushad
    push 2
    push ecx
    call _vib_dispatch_die
    add esp, 8
    popad
    popfd
    jmp dword ptr [_vib_tramp_2]

/* ---- stub 3: 用户位置包（通知 0x16 handler） ---- */
.globl _vib_stub_3
_vib_stub_3:
    pushfd
    pushad
    push 3
    push ecx
    call _vib_dispatch_walk
    add esp, 8
    popad
    popfd
    jmp dword ptr [_vib_tramp_3]

/* ---- stub 4: 赛季额外震屏 setter (90JP idx8) -> VEV_KILL(21) ----
 * thiscall(this=scene, a1=振幅, a2=时长); 90CNX/95CN
 * 0x02904F00 / 0x02D21580 与 90JP 0x01EC95E0 逐指令同构。 */
.globl _vib_stub_4
_vib_stub_4:
    pushfd
    pushad
    mov ebx, [esp + 36]          /* retaddr */
    mov esi, [esp + 40]          /* 振幅 */
    mov edi, [esp + 44]          /* 时长 ms */
    push ebx
    push edi
    push esi
    push ecx                     /* this */
    call _vib_dispatch_season_shake
    add esp, 16
    popad
    popfd
    jmp dword ptr [_vib_tramp_4]

/* ---- stub 5: [shake screen] 收口 (90JP idx6: 零发射, 仅日志) ----
 * cdecl: [esp+4]=强度, [esp+8]=时间。 */
.globl _vib_stub_5
_vib_stub_5:
    pushfd
    pushad
    mov ebx, [esp + 36]
    mov esi, [esp + 40]
    mov edi, [esp + 44]
    push ebx
    push edi
    push esi
    push 0                       /* obj 无 */
    call _vib_dispatch_shake_screen
    add esp, 16
    popad
    popfd
    jmp dword ptr [_vib_tramp_5]

/* ---- stub 6: 相机直接写 setter (90JP idx7: 诊断专用, 仅日志) ---- */
.globl _vib_stub_6
_vib_stub_6:
    pushfd
    pushad
    mov esi, [esp + 40]          /* flag byte */
    mov edi, [esp + 44]          /* strength bits */
    push edi
    push esi
    push ecx                     /* camera this */
    call _vib_dispatch_cam_setter
    add esp, 12
    popad
    popfd
    jmp dword ptr [_vib_tramp_6]
