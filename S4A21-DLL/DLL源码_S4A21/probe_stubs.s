# ============================================================
# S4A21 采集探针 stub (GNU as / clang 集成汇编, i686, Intel 语法)
# ------------------------------------------------------------
# 一个通用桩: 保存现场 -> 抓 this(原 ecx) + 栈参 a1..a5 + retaddr
#             -> call C 侧 vib_ploga(idx, thi, a1..a5, ret)
#             -> 还原 -> 跳到本探针的 trampoline(原指令 + 跳回)
#
# 栈布局(关键, 动手前先核对):
#   进入 stub 时:      [esp+0]=retaddr  [esp+4]=a1  [esp+8]=a2 ...
#   pushad 后(+32):    见下
#   pushfd 后(+36):    [esp+0]=EFLAGS
#                      [esp+4]=EDI   [esp+8]=ESI  [esp+12]=EBP
#                      [esp+16]=原ESP [esp+20]=EBX [esp+24]=EDX
#                      [esp+28]=原ECX [esp+32]=原EAX
#                      [esp+36]=retaddr
#                      [esp+40]=a1  [esp+44]=a2  [esp+48]=a3
#                      [esp+52]=a4  [esp+56]=a5  [esp+60]=a6
#   ★ 实机教训(90JP): [esp+28] 才是原 ECX(this)。注释写错会抓成 EAX,
#     导致"状态归属"错乱 —— 改本文件后必须反汇编产物复核这几条 mov。
# ============================================================
.intel_syntax noprefix
.code32
.text

.extern _vib_ploga

.macro PSTUB idx
.globl _vib_pstub_\idx
_vib_pstub_\idx:
    pushad
    pushfd
    mov ebp, [esp+40]           /* a1 */
    mov eax, [esp+44]           /* a2 */
    mov ecx, [esp+48]           /* a3 */
    mov edx, [esp+52]           /* a4 */
    mov ebx, [esp+56]           /* a5 */
    mov esi, [esp+28]           /* this = 原 ECX */
    mov edi, [esp+36]           /* retaddr */
    push edi
    push ebx
    push edx
    push ecx
    push eax
    push ebp
    push esi
    push \idx
    call _vib_ploga
    add esp, 32
    popfd
    popad
    mov eax, _vib_tramp_\idx
    jmp eax
.endm

    PSTUB 0
    PSTUB 1
    PSTUB 4
    PSTUB 5
    PSTUB 6
    PSTUB 7
    PSTUB 8

# ============================================================
# PSTUBR: "整函数替换"桩 —— 给需要拿到原函数返回值的探针用(idx2 dstr)
# ------------------------------------------------------------
# 与 PSTUB 的区别: PSTUB 是"看一眼就走"(call C 后再跳 trampoline 继续原函数);
# PSTUBR 是"我替你实现这个函数": C 侧 vib_on_str 内部经 trampoline 调原函数,
# 把返回值原样带回, 本桩直接 ret 回原调用者, *不再*跳 trampoline(否则会跑两遍)。
# 要求: 目标函数必须是 cdecl(参数由调用者清理) —— 0x027BAB90 的尾声是
#       `mov esp,ebp; pop ebp; ret` ✓
# 栈: 入口 [esp+0]=ret [esp+4]=arg1 [esp+8]=arg2
# ============================================================
.extern _vib_on_str
.globl _vib_pstub_2
_vib_pstub_2:
    push dword ptr [esp+8]      /* arg2 (charset) */
    push dword ptr [esp+8]      /* arg1 (enc: push 后原 [esp+4] 变成 [esp+8]) */
    call _vib_on_str
    add esp, 8
    ret

.end
