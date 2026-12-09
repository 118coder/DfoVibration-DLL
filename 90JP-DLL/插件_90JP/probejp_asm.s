# ============================================================
# 90JP 探针 stub (GNU as, i686, Intel syntax)
# 每个 stub: 保存现场 -> push 探针号 -> call C 计数器 -> 还原 -> 跳 trampoline
# 与 90US hooks_asm.s 同构, 但只计数(标定期不发事件), 极短。
# ============================================================
.intel_syntax noprefix
.code32
.text

.extern _vib_plog

.macro PSTUB idx
.globl _vib_pstub_\idx
_vib_pstub_\idx:
    pushad
    pushfd
    push \idx
    call _vib_plog
    add esp, 4
    popfd
    popad
    mov eax, _vib_ptramp_\idx
    jmp eax
.endm

    PSTUB 0
    PSTUB 1
    PSTUB 2
    PSTUB 3
    PSTUB 4
    PSTUB 5
    PSTUB 6
    PSTUB 7
    PSTUB 8
    PSTUB 9
    PSTUB 10
    PSTUB 11
    PSTUB 12

.end
