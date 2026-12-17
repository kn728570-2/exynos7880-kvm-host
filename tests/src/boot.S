.section .text.boot,"ax"
.global _start
_start:
    ldr x0, =0x47f00000
    mov sp, x0
    msr daifset, #0xf
    mrs x0, cpacr_el1
    orr x0, x0, #0x300000
    msr cpacr_el1, x0
    isb
    ldr x0, =vectors
    msr vbar_el1, x0
    isb
    ldr x0, =__bss_start
    ldr x1, =__bss_end
0:
    cmp x0, x1
    b.hs 1f
    str xzr, [x0], #8
    b 0b
1:
    mrs x0, CurrentEL
    ldr x1, =guest_current_el
    str x0, [x1]
    bl guest_main
2:  wfi
    b 2b

.macro vector sym
    .balign 128
    b \sym
.endm
.section .text.vectors,"ax"
.balign 2048
.global vectors
vectors:
    vector exception_sync
    vector exception_irq
    vector exception_fiq
    vector exception_serror
    vector exception_sync
    vector exception_irq
    vector exception_fiq
    vector exception_serror
    vector exception_sync
    vector exception_irq
    vector exception_fiq
    vector exception_serror
    vector exception_sync
    vector exception_irq
    vector exception_fiq
    vector exception_serror

.macro save_regs
    sub sp,sp,#256
    stp x0,x1,[sp,#0]
    stp x2,x3,[sp,#16]
    stp x4,x5,[sp,#32]
    stp x6,x7,[sp,#48]
    stp x8,x9,[sp,#64]
    stp x10,x11,[sp,#80]
    stp x12,x13,[sp,#96]
    stp x14,x15,[sp,#112]
    stp x16,x17,[sp,#128]
    stp x18,x19,[sp,#144]
    stp x20,x21,[sp,#160]
    stp x22,x23,[sp,#176]
    stp x24,x25,[sp,#192]
    stp x26,x27,[sp,#208]
    stp x28,x29,[sp,#224]
    str x30,[sp,#240]
.endm
.macro load_regs
    ldp x0,x1,[sp,#0]
    ldp x2,x3,[sp,#16]
    ldp x4,x5,[sp,#32]
    ldp x6,x7,[sp,#48]
    ldp x8,x9,[sp,#64]
    ldp x10,x11,[sp,#80]
    ldp x12,x13,[sp,#96]
    ldp x14,x15,[sp,#112]
    ldp x16,x17,[sp,#128]
    ldp x18,x19,[sp,#144]
    ldp x20,x21,[sp,#160]
    ldp x22,x23,[sp,#176]
    ldp x24,x25,[sp,#192]
    ldp x26,x27,[sp,#208]
    ldp x28,x29,[sp,#224]
    ldr x30,[sp,#240]
    add sp,sp,#256
.endm
exception_irq:
    save_regs
    bl guest_irq_handler
    load_regs
    eret
exception_sync:
    save_regs
    mrs x0,esr_el1
    mrs x1,elr_el1
    bl guest_sync_handler
    load_regs
    eret
exception_fiq: b exception_sync
exception_serror: b exception_sync
.section .bss,"aw",%nobits
.balign 8
.global guest_current_el
guest_current_el: .skip 8
