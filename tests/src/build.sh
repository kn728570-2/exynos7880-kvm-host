#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
for mode in counter timer irq;do
 aarch64-linux-gnu-gcc -c -O2 -ffreestanding -fno-stack-protector -fno-pic -mgeneral-regs-only -march=armv8-a -D"MODE_${mode^^}" -o "bin/$mode.o" src/guest.c
 aarch64-linux-gnu-gcc -c -ffreestanding -march=armv8-a -o bin/boot.o src/boot.S
 aarch64-linux-gnu-ld -nostdlib -T src/linker.ld -o "bin/$mode.elf" bin/boot.o "bin/$mode.o"
 aarch64-linux-gnu-objcopy -O binary "bin/$mode.elf" "bin/$mode.bin"
 aarch64-linux-gnu-objdump -d "bin/$mode.elf" > "disasm/$mode.disasm"
 echo "BUILT $mode"; wc -c "bin/$mode.bin"; sha256sum "bin/$mode.bin"
done
