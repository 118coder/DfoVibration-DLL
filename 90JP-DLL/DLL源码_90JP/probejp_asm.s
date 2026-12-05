# ============================================================
# 90JP 探针 stub (GNU as, i686, Intel syntax)  v0.9j
# PSTUBA: 保存现场 -> 抓 this(原ecx)+a1..a6 -> call C -> 还原 -> 跳 trampoline
# 栈布局: pushad+pushfd 后 [esp+0]=flags [esp+4..32]=regs [esp+36]=ret
#         [esp+40]=a1 ... [esp+60]=a6; 原 ecx 在 [esp+28]
# ============================================================
.intel_syntax noprefix
.code32
.text

.extern _vib_ploga

.macro PSTUBA idx
.globl _vib_pstuba_\idx
_vib_pstuba_\idx:
    pushad
    pushfd
    mov ebp, [esp+40]           /* a1 */
    mov eax, [esp+44]           /* a2 */
    mov ecx, [esp+48]           /* a3 */
    mov edx, [esp+52]           /* a4 */
    mov ebx, [esp+56]           /* a5 */
    mov esi, [esp+60]           /* a6 */
    mov edi, [esp+28]           /* this = 原 ecx */
    push esi
    push ebx
    push edx
    push ecx
    push eax
    push ebp
    push edi
    push \idx
    call _vib_ploga
    add esp, 32
    popfd
    popad
    mov eax, _vib_ptramp_\idx
    jmp eax
.endm

/* v0.9k: PSTUBB = cdecl 函数捕获(idx, retaddr, a1..a6)
 * 用途: 飘字创建入口 0x00D84500(90US sub_E03210 同构)。
 * cdecl: [esp+0]=retaddr [esp+4]=a2 ... [esp+0x14]=a6(类型标志位)。
 * pushad+pushfd 后 [esp+36]=retaddr, a2..a6 在 [esp+40..60]。 */
.extern _vib_plogb
.macro PSTUBB idx
.globl _vib_pstubb_\idx
_vib_pstubb_\idx:
    pushad
    pushfd
    mov ebp, [esp+40]           /* a2 */
    mov eax, [esp+44]           /* a3 */
    mov ecx, [esp+48]           /* a4 */
    mov edx, [esp+52]           /* a5 */
    mov ebx, [esp+56]           /* a6(类型标志) */
    mov esi, [esp+36]           /* retaddr */
    xor edi, edi                /* this 无(cdecl) */
    push esi
    push ebx
    push edx
    push ecx
    push eax
    push ebp
    push edi
    push \idx
    call _vib_plogb
    add esp, 32
    popfd
    popad
    mov eax, _vib_ptramp_\idx
    jmp eax
.endm

/* v0.9h: dstr unwrap capture stub (保留)
 * unwrap(enc) 入口: [esp+0]=retaddr [esp+4]=enc; pushad+pushfd 后
 * [esp+36]=retaddr [esp+40]=enc。 */
.globl _vib_strstub
_vib_strstub:
    pushad
    pushfd
    mov eax, [esp+40]           /* enc */
    mov edx, [esp+36]           /* retaddr */
    push edx
    push eax
    call _vib_str_capture
    add esp, 8
    popfd
    popad
    mov eax, _vib_stramp
    jmp eax

/* ============================================================
 * ★v1.4.0-DIAG: PSTUBD = cdecl **全参数**捕获(idx, retaddr, a1..a6)
 * ------------------------------------------------------------
 * 起因(2026-10-16 铁证, 见 交接文档 §49):
 *   idx4 fontCreate(D84500) 用 PSTUBB 只抓到 arg1+arg5。实测 arg1 是
 *   **整场恒定的常量**(0x0AFE0000 / 0x0A700000; 353 条只有 1 个值) → 它
 *   **不是**注释里写的"飘字宿主单位"(大概率是飘字管理器单例); 而把 arg5
 *   当"类型标志位"分类出来的通道分布与 90US 差 10 倍以上(命中 4.1% vs 69.4%)。
 *   另: 90US 宿主收到的 a6 **只有 5 个单一位取值**(0x01/0x02/0x04/0x10/0x20),
 *   我们读到的却是 52 个值、绝大多数多位组合 ⇒ 极可能**读错了栈参**。
 *  ⇒ 本桩把 D84500 的 6 个栈参 + retaddr 全抓下来交给日志, 一轮实测即可判定
 *    "哪个栈参才是真正的类型标志位"(判据: 取值只有 ~5 个单一位)。
 *  栈布局(cdecl): [esp+0]=retaddr, [esp+4]=arg1 ... [esp+0x18]=arg6;
 *    pushad+pushfd 后 [esp+36]=retaddr, arg1=[esp+40] ... arg6=[esp+60]。
 * **本桩不改变任何发射行为**: 下方 C 侧仍按 arg5(a5) 分类, 与 v1.3.0 一致。
 * ============================================================ */
.extern _vib_flog
.macro PSTUBD idx
.globl _vib_pstubd_\idx
_vib_pstubd_\idx:
    pushad
    pushfd
    mov ebp, [esp+40]           /* arg1 */
    mov eax, [esp+44]           /* arg2 */
    mov ecx, [esp+48]           /* arg3 */
    mov edx, [esp+52]           /* arg4 */
    mov ebx, [esp+56]           /* arg5 */
    mov edi, [esp+60]           /* arg6 */
    mov esi, [esp+36]           /* retaddr */
    push esi
    push edi
    push ebx
    push edx
    push ecx
    push eax
    push ebp
    push \idx
    call _vib_flog
    add esp, 32
    popfd
    popad
    mov eax, _vib_ptramp_\idx
    jmp eax
.endm

    PSTUBA 0
    PSTUBA 1
    PSTUBA 2
    PSTUBA 3
    PSTUBD 4
    PSTUBB 5
    PSTUBB 6
    PSTUBA 7
    PSTUBA 8
    PSTUBA 9
    PSTUBA 10

.end
