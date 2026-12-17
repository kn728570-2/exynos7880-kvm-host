#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
aarch64-linux-gnu-gcc -c -ffreestanding -march=armv8-a+crypto -o bin/crypto_ops.o src/crypto_ops.S
for mode in aes sha pmull combined negative;do
 aarch64-linux-gnu-gcc -c -O2 -ffreestanding -fno-stack-protector -fno-pic -mgeneral-regs-only -march=armv8-a+crypto -D"MODE_${mode^^}" -o "bin/crypto_$mode.o" src/crypto_guest.c
 aarch64-linux-gnu-ld -nostdlib -T src/linker.ld -o "bin/crypto_$mode.elf" bin/boot.o bin/crypto_ops.o "bin/crypto_$mode.o"
 aarch64-linux-gnu-objcopy -O binary "bin/crypto_$mode.elf" "bin/crypto_$mode.bin"
 aarch64-linux-gnu-objdump -d "bin/crypto_$mode.elf" > "disasm/crypto_$mode.disasm"
 echo "BUILT $mode"; wc -c "bin/crypto_$mode.bin";sha256sum "bin/crypto_$mode.bin"
done
