.text
.balign 64
.globl nested_v2
.type nested_v2,@function
nested_v2:
    movl (%rdi),%eax
    testl $1,%eax
    jz outer_zero_v2
    .balign 64
    movl (%rsi),%eax
    testl $1,%eax
    jz result_7_v2
    .balign 64
    movl $3,%eax
    .rept 96
    nop
    .endr
    ret
.balign 64
result_7_v2:
    movl $7,%eax
    .rept 96
    nop
    .endr
    ret
.balign 64
outer_zero_v2:
    movl (%rsi),%eax
    testl $1,%eax
    jz result_17_v2
    .balign 64
    movl $11,%eax
    .rept 96
    nop
    .endr
    ret
.balign 64
result_17_v2:
    movl $17,%eax
    .rept 96
    nop
    .endr
    ret
.size nested_v2,.-nested_v2
.balign 64
.globl reuse_v2_0
.type reuse_v2_0,@function
reuse_v2_0:
    .rept 48
    nop
    .endr
    leal 1(%rdi),%eax
    ret
.size reuse_v2_0,.-reuse_v2_0
.balign 64
.globl reuse_v2_1
.type reuse_v2_1,@function
reuse_v2_1:
    .rept 48
    nop
    .endr
    leal 3(%rdi),%eax
    ret
.size reuse_v2_1,.-reuse_v2_1
.section .note.GNU-stack,"",@progbits
