@ crt0.s - minimal ARMv5TE startup stub for a DX2 app bank.
@
@ UNVERIFIED: how the OS loader calls into an app, and what state it leaves
@ (registers, stack) are not confirmed here. This stub makes the most
@ conservative assumption that works for a managed loader: don't trust
@ incoming sp, set up our own stack inside this bank's reserved memory,
@ zero .bss, call dx2_main(), then return to the caller address in lr
@ (matching vtechvibes' documented convention of "returns zero to the
@ loader" rather than attempting any kind of process-exit call, which is
@ unconfirmed and could hang or crash the watch).
@
@ Layout produced by linker.ld:
@   0x00  header: load_address, entry_address, initialized_size, memory_size
@   0x10  this stub, then .text/.rodata/.data
@   ...   .bss (not stored in the file; OS must zero RAM to memory_size -
@         we zero it ourselves too, to not depend on that)
@   top of memory_size: our stack, growing down

.syntax unified
.arch armv5te
.text
.global _start
.extern dx2_main
.extern __bss_start__
.extern __bss_end__
.extern __memory_size__

_start:
    @ preserve the loader's return address; every exit path uses it
    mov     r4, lr

    @ stack = load_address + memory_size, 8-byte aligned, minus a safety margin
    ldr     r0, =__memory_size__
    ldr     r1, =_start
    add     sp, r1, r0
    bic     sp, sp, #7
    sub     sp, sp, #64

    @ zero .bss
    ldr     r0, =__bss_start__
    ldr     r1, =__bss_end__
    mov     r2, #0
1:  cmp     r0, r1
    bge     2f
    str     r2, [r0], #4
    b       1b
2:
    bl      dx2_main

    mov     pc, r4
.pool
