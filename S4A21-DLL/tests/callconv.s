# 测试宿主的调用辅助: 精确模拟游戏里的 thiscall(ecx=this, 栈参, 被调者清栈)
.intel_syntax noprefix
.code32
.text

# int call_hit(void *fn, void *nameObj, int lo, int hi, int ts)  cdecl 包装
.globl _call_hit
_call_hit:
    push ebp
    mov ebp, esp
    push dword ptr [ebp+24]      # ts
    push dword ptr [ebp+20]      # hi
    push dword ptr [ebp+16]      # lo
    push dword ptr [ebp+12]      # nameObj
    xor ecx, ecx                 # this = NULL
    call dword ptr [ebp+8]       # 被调者 ret 0x10 自行清 4 个栈参
    mov esp, ebp
    pop ebp
    ret

# int call_back(void *fn, void *actor)   # 真实函数会读 [ebp+8], 必须带栈参
.globl _call_back
_call_back:
    push ebp
    mov ebp, esp
    xor ecx, ecx
    call dword ptr [ebp+8]
    pop ebp
    ret

# void call_v(void *fn)          # 无栈参的 thiscall handler
.globl _call_v
_call_v:
    push ebp
    mov ebp, esp
    xor ecx, ecx
    call dword ptr [ebp+8]
    pop ebp
    ret

# void call_shake(void *fn, DWORD str_bits, DWORD a2, DWORD a3)
#   真实函数 thiscall + 10 个栈参 + ret 0x28(被调者清 40 字节), 必须压满 10 个
.globl _call_shake
_call_shake:
    push ebp
    mov ebp, esp
    push 0
    push 0
    push 1                     # a8 = enable (0 会被当成"关闭震屏")
    push 0
    push 0
    push 0
    push 0
    push dword ptr [ebp+20]      # a3 = 优先级
    push dword ptr [ebp+16]      # a2
    push dword ptr [ebp+12]      # a1 = 强度(float 位模式)
    xor ecx, ecx
    call dword ptr [ebp+8]       # ret 0x28 清 10 个栈参
    pop ebp
    ret

# void call_cam(void *fn, DWORD a1, DWORD a2)
.globl _call_cam
_call_cam:
    push ebp
    mov ebp, esp
    push dword ptr [ebp+16]
    xor ecx, ecx
    call dword ptr [ebp+8]       # ret 8 自行清栈
    pop ebp
    ret

# void *call_dstr(void *fn, const char *enc, int cs)   # cdecl
.globl _call_dstr
_call_dstr:
    push ebp
    mov ebp, esp
    push dword ptr [ebp+16]
    push dword ptr [ebp+12]
    call dword ptr [ebp+8]
    add esp, 8
    pop ebp
    ret

.end
