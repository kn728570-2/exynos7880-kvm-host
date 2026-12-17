.text
.arch armv8-a+crypto
.global crypto_aes128
.type crypto_aes128,%function
crypto_aes128:
    ldr q0,[x0]
    mov x3,x1
    mov x4,#9
1:
    ldr q1,[x3],#16
    aese v0.16b,v1.16b
    aesmc v0.16b,v0.16b
    subs x4,x4,#1
    b.ne 1b
    ldr q1,[x3],#16
    aese v0.16b,v1.16b
    ldr q1,[x3]
    eor v0.16b,v0.16b,v1.16b
    str q0,[x2]
    ret

.global crypto_sha256h_fixed
.type crypto_sha256h_fixed,%function
crypto_sha256h_fixed:
    ldr q0,[x0]
    ldr q1,[x1]
    ldr q2,[x2]
    sha256h q0,q1,v2.4s
    str q0,[x3]
    ret

.global crypto_sha256su0_fixed
.type crypto_sha256su0_fixed,%function
crypto_sha256su0_fixed:
    ldr q0,[x0]
    ldr q1,[x1]
    sha256su0 v0.4s,v1.4s
    str q0,[x2]
    ret

.global crypto_pmull64_fixed
.type crypto_pmull64_fixed,%function
crypto_pmull64_fixed:
    ldr d0,[x0]
    ldr d1,[x1]
    pmull v0.1q,v0.1d,v1.1d
    str q0,[x2]
    ret

.global crypto_trigger_undefined
.type crypto_trigger_undefined,%function
crypto_trigger_undefined:
    .inst 0x00000000
    ret
