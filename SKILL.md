---
name: exynos7880-kvm
description: Build, install through recovery, reproduce and port the Exynos 7880 KVM kernel and legacy QEMU compatibility patches. Use for Galaxy A5 SM-A520W bring-up, SD-root Linux, kernel build mismatches, EL2/KVM diagnostics, or testing another compatible board.
compatibility: Linux build host, Git, GNU build tools, AArch64 cross-compiler; physical tests require an authorized device, TWRP or an equivalent validated recovery, and separately obtained target-specific boot inputs.
---

# Exynos 7880 KVM: start-to-finish procedure

Follow the numbered stages in order. A stage already supported by a matching receipt does not need to be repeated. When a stage fails, fix the first failing operation; do not restart the entire procedure. This skill is usable without access to our original workstations or private project.

## 0. Establish the current state

Read [README.md](README.md), [RECOVERY_FIRST.md](docs/RECOVERY_FIRST.md), [BUILD.md](docs/BUILD.md), [SD_ROOT.md](docs/SD_ROOT.md), [KERNEL_CHANGES.md](docs/KERNEL_CHANGES.md), and [HARDWARE_PORTABILITY.md](docs/HARDWARE_PORTABILITY.md). Use actual source and receipts, not guesses.

Record the task, target model/firmware, current device environment, source commit, existing artifacts, available tools and last passed stage. Inspect the checkout and host before requesting missing information. Ask the owner only for unavailable essential facts or physical actions. Do not request an approval to perform ordinary read-only inspection or compilation.

**First decision: is working recovery already available?**

- YES: keep it. Use ADB/TWRP. Do not invoke Odin/Heimdall for routine development.
- NO: establish a supported, owner-authorized recovery installation or restoration route. Follow the target-specific recovery instructions once. Do not keep replacing RECOVERY with experimental kernels.
- UNKNOWN: inspect USB and ADB state first. Do not issue a write to find out.

On our SM-A520W, TWRP was kept in RECOVERY; the experimental kernel was installed in BOOT using a recovery ZIP. Once the native kernel worked, subsequent experiments used only the SD root.

## 1. Disarm old automation

Use the read-only process/service inspection in RECOVERY_FIRST.md. Look for orphaned flash processes, looping scripts, timers, cron, USB event handlers and remote tool servers capable of writing partitions. Identify and stop/disarm only the conflicting jobs, with appropriate authority. Preserve their logs.

Never create an automatic flashing loop. One authorized write, one recorded result. A failed USB handshake requires diagnosis, not an indefinite retry. A long-running process must have an owner, PID, log, deadline and a way to terminate it. Do not confuse continued host-side build work with waiting for a device action.

Exit condition: a known operator controls the phone, no autonomous writer is active, and working recovery/backup route is identified.

## 2. Build from known sources

Run from the contribution checkout:

```sh
git rev-parse HEAD
sha256sum -c SHA256SUMS.txt
```

The manifest covers the original payload, not later documentation. Follow BUILD.md exactly for the kernel:

- upstream commit 93a78c2ff693ca58df00c1b50b07f1ea9eb06840;
- patch kernel/patches/0001-exynos7880-kvm.patch;
- config kernel/configs/SM-A520W.accepted.config;
- GCC 6.4.0 Buildroot 2018.02-rc2;
- build target Image, ARCH=arm64.

Check available filesystem space and memory first. Do not build on a damaged or full filesystem. On a storage-limited host, a clean build with KCFLAGS="-Os -g0" KAFLAGS="-g0" succeeded; record the flag change. Do not silently change source, configuration or compiler.

Expected accepted config SHA-256: 8d11a581d677f4af05df516395a09dca901e27a660add37ed3a8e4a408243f9a.
Accepted physical Image SHA-256: fb54322480332ebd1cca8a6e15a024d39857568da6e7e0ceb3fd9b533d3f4ead.

If hashes differ, check size, differing ranges, symbol addresses, build metadata, build ID and embedded CPIO mtimes. The independent build differed by 381 explained bytes; do not assume every future mismatch has the same cause. Do not repair an Image by copying bytes from the reference. The inherited ECT modpost warning is documented in the binary comparison receipt. Do not change KVM to remove it.

Exit condition: complete ARM64 Image, config and compiler verified, build log/hash preserved.

## 3. Prepare boot package and SD root

This is an offline stage. Do not touch a partition.

Follow the explicit layout and input list in RECOVERY_FIRST.md and SD_ROOT.md. Obtain lawful target-specific stock DT, a suitable static AArch64 BusyBox, a compatible Linux root, a boot packer and trusted recovery installer tooling. The exact original external initramfs and update-binary are not shipped. Do not make up missing files or copy private/vendor payloads into this repository.

Use the target's actual boot header/geometry. Verify component lengths, alignment, digest, DT identity and partition capacity. The Canadian and European DT packages are not interchangeable by assumption. An offline-valid image does not establish that the bootloader accepts it.

Prepare an actual external ext4 partition, not an image file on the card. Match the root marker between the initramfs and SD root, confirm executable /init and its interpreter, and check the QEMU/library closure. The observed external SD slot reports removable=0; only allow that independently identified slot. Build root handoff using direct BusyBox switch_root and record boot logs before moving mounts.

Exit condition: verified package and root, with all artifacts hashed. If a required input is missing, report its exact name and continue independent offline tasks; do not invent a success.

## 4. Recovery-first installation

Follow RECOVERY_FIRST.md sections 2–6. Select one ADB serial locally. Verify recovery, target model, BOOT/RECOVERY mappings and the backup/readback size. On the tested device BOOT resolved to mmcblk0p10, RECOVERY to mmcblk0p11. Verify, never assume.

If the needed native BOOT is already installed, skip the write. Otherwise obtain explicit authorization for the exact candidate BOOT-only ZIP. Preserve recovery. Install it once through TWRP, capture the return code, read BOOT back and compare the full candidate with the readback prefix. No automatic write retries, no system/userdata/PIT/bootloader changes.

Exit condition: installation receipt and byte-verified BOOT write, or an existing verified native BOOT. A successful write is not a successful boot.

## 5. Establish native Linux

Stage a bounded boot selector on the verified external SD root through TWRP. Save the previous selector and hashes. Boot once into the native kernel. Capture the kernel-entry, ROOT_VERIFIED, switch_root and root-entry witnesses; collect kernel ring and persistent logs. ADB may disappear; do not treat that or the splash as a boot failure.

Return to TWRP after the bounded test. Recover logs before changing anything. Use RECOVERY_FIRST.md section 7 to classify the first failure. Missing logs are not a unique diagnosis. Do not reflash merely to fix an SD marker, interpreter or missing userland binary.

The EL2 software flag and preinit message are not proof of ownership. Force mode may ignore a nonzero monitor return. Actual KVM execution is the next separate milestone.

Exit condition: native Linux root entered and logs collected; /dev/kvm and KVM API checked.

## 6. Build and run the generic KVM tests

Use QEMU 10.0.2 with the first three pinned patches from qemu/patches, in order, for original single-vCPU reproduction; see BUILD.md. For the later four-vCPU candidate apply patch 4 as well and follow SMP.md. Verify the resulting binary and runtime dependencies. Run the capability probe on the native host. IOEVENTFD=0, IRQFD=0 and ARM_USER_IRQ=0 were measured on our kernel; do not assume other hosts report those values.

Build payloads from the repository root:

```sh
mkdir -p tests/bin tests/disasm
bash tests/src/build.sh
bash tests/src/build_crypto.sh
```

Stage the eight binaries and tests/src/qemu-trace.events, probe and QEMU on the SD root; verify hashes and the selected boot script. Use the exact one-vCPU command pattern in BUILD.md: virt,gic-version=2, cpu host, accel kvm, 128 MiB, no fallback. Keep UART, trace and stderr in distinct files. Use a fresh run directory, finite deadlines, and terminate/reap only the QEMU process started for this lane. Persist logs even on failure.

Expected independent markers (not sufficient alone):

| Lane | Guest witness |
|---|---|
| counter | A5_KVM_TIMER_COUNTER_OK |
| timer | A5_KVM_TIMER_GUEST_STATE_PASS |
| irq | A5_KVM_IRQ_LINE_GUEST_STATE_PASS |
| crypto_aes | A5_KVM_AES_EXTENSION_OK |
| crypto_sha | A5_KVM_SHA256_EXTENSION_OK |
| crypto_pmull | A5_KVM_PMULL_EXTENSION_OK |
| crypto_combined | A5_KVM_ARMV8_CRYPTO_OK aes=PASS sha256=PASS pmull=PASS |
| crypto_negative | A5_KVM_NEGCTRL_UNDEF_CAUGHT |

Check actual KVM_RUN, typed VGICv2 creation type=5, test=0, rc=0, guest output, handler memory and exception counts. Timer PPI 27 and ordinary SPI 33 must reach their own handlers. Compare crypto output to the sealed vectors; the negative control must catch one expected undefined instruction. Report raw CNTFRQ_EL0; 26 MHz is the tested bare-metal fallback, not a universal clock value. A timeout alone is not acceptance.

When a lane fails, inspect its stderr, trace and UART before modifying the implementation. Other lanes may continue independently. A TCG run can debug the guest but cannot count as KVM hardware acceptance.

Exit condition: per-lane PASS, FAIL or NOT_EXECUTED with receipts.

## 7. Iterate without reflashing

A subsequent physical run reached four-vCPU Debian Linux initramfs userspace with PSCI, per-CPU timers and IPIs passing. See [SMP.md](docs/SMP.md); standalone generic rerun remains required. Later internal eMMC host boot with automatic Wi-Fi SSH and framebuffer also passed on this unit. Do not infer generic internal-storage installation support; SD-first remains the default.

If kernel code is unchanged, do not rebuild or reinstall BOOT. Return to recovery, mount the verified SD root, update only the needed files/selector, sync, boot once, collect logs. Maintain the previous working selector. If a new kernel is truly required, repeat stages 2–5 for that candidate only.

For another region, firmware version or board, repeat the hardware-specific identification and evidence stages. Do not infer European model support, eight-vCPU support, full disk-backed Linux boot, power-management behavior or other untested features. Separate the original single-vCPU acceptance from the later four-vCPU initramfs acceptance.

## 8. Publish evidence, not assumptions

Record source/config/compiler/boot/QEMU/guest hashes; device model and firmware without serials; exact commands, exit codes, log files and first failing witness. Distinguish OBSERVED, SOURCE, INFERENCE and NOT TESTED. Keep original evidence immutable. The known reference files are:

- evidence/SM-A520W/recovery-first-install-20261123.md
- evidence/SM-A520W/acceptance-20261123.json
- evidence/SM-A520W/independent-source-rebuild-20261123.json
- evidence/SM-A520W/binary-comparison-20261123.md

Do not publish device identifiers, keys, credentials or proprietary firmware. Separate changes to kernel, QEMU, board integration and tests. Follow CONTRIBUTING.md and the destination's actual contribution rules. Do not send AI-generated or AI-derived contributions to QEMU under its current policy. Never invent an author sign-off or test receipt. This skill authorizes no hardware write or public submission by itself.

## Compact handoff for another assistant

Report: current stage; last verified result and receipt; earliest failing operation (if any); exact next command or owner action; changed files; remaining untested items. Do not restart at stage zero unless the recorded evidence no longer applies.
