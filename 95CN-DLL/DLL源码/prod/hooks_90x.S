/* ============================================================
 * 90 系新版 x86 inline hook stub (GNU as, Intel syntax, 经 cpp 预处理)
 * 偏移推导与 90CN 生产版一致：
 *   进入 stub 时 [esp0]=ret, [esp0+4]=arg1, [esp0+8]=arg2 ...
 *   pushfd(4)+pushad(32)=36 -> esp=E0=esp0-36
 *   再 push type(4) -> [E0+40]=ret, [E0+44]=arg1 ... [E0+40+4k]=argk
 *   FONT 的类型标志在 90CN 是第 6 个栈参（[E0+60]）；95CN 多一个前置栈参 -> +4
 * ============================================================ */
#include "vib_90x_addrs.h"

.intel_syntax noprefix
.code32
.text

.extern _vib_dispatch_font_hit
.extern _vib_dispatch_shake
.extern _vib_dispatch_die
.extern _vib_dispatch_walk
.extern _vib_tramp_0
.extern _vib_tramp_1
.extern _vib_tramp_2
.extern _vib_tramp_3

#define ARGOFF (60 + 4*VX_ARG_SHIFT)

/* ---- stub 0: 伤害飘字 ---- */
.globl _vib_stub_0
_vib_stub_0:
    pushfd
    pushad
    push 0
    mov eax, [esp + ARGOFF]      /* a6 -> 类型标志 */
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

/* ---- stub 1: 相机震动汇聚 ---- */
.globl _vib_stub_1
_vib_stub_1:
    pushfd
    pushad
    mov ebx, [esp + 36]          /* 返回地址 */
    mov esi, [esp + 40]          /* arg1 = 强度(float bits) */
    mov edi, [esp + 44]          /* arg2 = 时长 ms */
    push 1
    push ebx
    push edi
    push esi
    push ecx                     /* this */
    call _vib_dispatch_shake
    add esp, 20
    popad
    popfd
    jmp dword ptr [_vib_tramp_1]

/* ---- stub 2: 怪物死亡（通知 0x26 handler 入口） ---- */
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

/* ---- stub 3: 用户位置包（通知 0x16 handler 入口） ---- */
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
