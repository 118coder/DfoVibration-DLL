# ijl15 proxy thunks — 6 导出 = 内存间接 jmp (FF 25 <abs32 slot>), 不碰寄存器
# 用 .byte/.long 显式编码, 不依赖汇编器对 [sym] 的寻址模式选择
.intel_syntax noprefix
.code32
.text

.globl _ijlGetLibVersion
_ijlGetLibVersion:
    .byte 0xFF, 0x25
    .long _g_slot1

.globl _ijlInit
_ijlInit:
    .byte 0xFF, 0x25
    .long _g_slot2

.globl _ijlFree
_ijlFree:
    .byte 0xFF, 0x25
    .long _g_slot3

.globl _ijlRead
_ijlRead:
    .byte 0xFF, 0x25
    .long _g_slot4

.globl _ijlWrite
_ijlWrite:
    .byte 0xFF, 0x25
    .long _g_slot5

.globl _ijlErrorStr
_ijlErrorStr:
    .byte 0xFF, 0x25
    .long _g_slot6

.data
.globl _g_slot1
_g_slot1: .long 0
.globl _g_slot2
_g_slot2: .long 0
.globl _g_slot3
_g_slot3: .long 0
.globl _g_slot4
_g_slot4: .long 0
.globl _g_slot5
_g_slot5: .long 0
.globl _g_slot6
_g_slot6: .long 0

.end
