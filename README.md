# KVM on the Samsung Galaxy A5 (2017)

This is a patch for the Exynos 7880 Linux kernel, based on [the Exynos 7870 KVM work by sleirsgoevy](https://github.com/sleirsgoevy/exynos-kvm-patch). We tested it on a Canadian SM-A520W running Linux 3.18.140. The accompanying QEMU 10.0.2 compatibility patches address older KVM interfaces. Physical validation now includes a four-vCPU Debian Linux guest.

## Building the kernel

Start with the [Exynos7880-Linux kernel tree](https://github.com/Exynos7880-Linux/android_kernel_samsung_universal7880) at commit `93a78c2ff693ca58df00c1b50b07f1ea9eb06840`. We used GCC 6.4.0 from Bootlin's Buildroot 2018.02-rc2 toolchain.

From the directory containing this repository:

```sh
git clone https://github.com/Exynos7880-Linux/android_kernel_samsung_universal7880.git kernel-src
cd kernel-src
git checkout --detach 93a78c2ff693ca58df00c1b50b07f1ea9eb06840
git apply --check ../exynos7880-kvm/kernel/patches/0001-exynos7880-kvm.patch
git apply ../exynos7880-kvm/kernel/patches/0001-exynos7880-kvm.patch
git apply --check ../exynos7880-kvm/kernel/patches/0002-arm64-kvm-skip-smc-after-trap.patch
git apply ../exynos7880-kvm/kernel/patches/0002-arm64-kvm-skip-smc-after-trap.patch
git apply --check ../exynos7880-kvm/kernel/patches/0003-a5-sip-readonly-exit.patch
git apply ../exynos7880-kvm/kernel/patches/0003-a5-sip-readonly-exit.patch
cp ../exynos7880-kvm/kernel/configs/SM-A520W.accepted.config .config
# Put the matching cross-compiler on PATH first.
make ARCH=arm64 CROSS_COMPILE=aarch64-buildroot-linux-gnu- HOSTCC=gcc CCACHE= -j4 KCFLAGS="-Os" Image
```

The supplied config enables ARM KVM and disables TIMA and the Samsung CPU hotplug driver. RKP and KVM cannot coexist in this implementation. See [build notes](docs/BUILD.md) for the toolchain, QEMU patches and guest test commands.

The resulting Image is not a flashable boot image. We kept TWRP in RECOVERY, installed the native kernel in BOOT through a BOOT-only recovery ZIP, and used a native Linux root filesystem on an SD card. Once that kernel booted, we changed the test workloads on the card without reflashing. See [recovery-first bring-up](docs/RECOVERY_FIRST.md) and [SD-root notes](docs/SD_ROOT.md). If you have another A5, start by checking your own firmware and device tree. We have not tested the European SM-A520F, or even a second SM-A520W. See [hardware notes](docs/HARDWARE_PORTABILITY.md) before attempting a port.

## What works

On our SM-A520W, we ran an AArch64 guest using one vCPU under KVM, with an in-kernel GICv2. The architectural counter advanced, the virtual timer and a UART interrupt reached their guest handlers, and AES, SHA-256 and PMULL instruction tests matched their reference results. A separate undefined-instruction test reached the expected exception handler.

The [physical test results](evidence/SM-A520W/README.md) include the guest output and KVM traces. We also rebuilt the kernel from this patch on a second machine. Both Images were the same size, and all 381 differing bytes were accounted for by build metadata, CPIO timestamps and references to the version banner. The rebuilt Image has not itself been booted. [Build comparison](evidence/SM-A520W/binary-comparison-20261123.md).

On 2026-11-24 the same physical handset also booted Debian Linux 6.12.117 with four virtual CPUs, reached initramfs userspace, completed workers pinned to all four CPUs and powered off cleanly. Architectural timer and rescheduling/function-call IPI counts were nonzero on every vCPU. A 26 MHz device-tree timer property enables the Linux guest timer despite the observed zero CNTFRQ_EL0. The early secondary-power-state patch is included as a candidate; its standalone four-patch rebuild and physical rerun remain outstanding. See [multicore evidence](evidence/SM-A520W/smp-20261124.md) and [reproduction](docs/SMP.md).

The native host subsequently booted from internal eMMC without an SD card or USB tether; Wi-Fi SSH and the framebuffer console started automatically. This is a host-operation milestone, not a generic installer or a new kernel portability claim. The original SD/recovery instructions remain the conservative reproduction route.

## Known limitations

- The guest reads zero from CNTFRQ_EL0. Bare-metal tests use the measured platform reference; the tested Linux guest uses an explicit 26 MHz DT timer property. This is not a universal frequency or a correction to the raw register.
- The old KVM driver lacks IOEVENTFD and IRQFD. The supplied QEMU patches restore capability-dependent paths rather than requiring those interfaces.
- Four guest CPUs and Linux initramfs userspace have passed on this handset; more than four vCPUs, general distribution boot from virtual disk, suspend/resume, CPU hotplug, migration and other devices remain untested.
- The firmware handover may fail or hang. This kernel changes the vendor security configuration and is intended for an owner-controlled research device, not daily use. Keep a verified recovery path.

## Technical details

The stock boot path starts Linux at EL1. Our patch adapts the reference EL2 initialization sequence and the subsequent KVM initialization, including the virtual timer path. Some additional changes concern host integration and are not demonstrated prerequisites for KVM.

The [kernel notes](docs/KERNEL_CHANGES.md) explain the source changes file by file, and the [QEMU notes](docs/QEMU_CHANGES.md) explain the capability workarounds. We've kept the tested patch intact so the code and evidence can be compared directly.

If you're using an AI coding assistant to reproduce the build or investigate another board, the optional [SKILL.md](SKILL.md) points it to the relevant sources, checks and limitations.

## Credits

Thanks to sleirsgoevy for the original Exynos 7870 work, and to the Samsung, Linux, Exynos7880-Linux and QEMU contributors whose code this builds on. See [CREDITS.md](CREDITS.md), [source provenance](docs/PROVENANCE.md) and [LICENSE](LICENSE).

This repository is currently a source review. See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).

## Kernel profiles, CI and installation

GitHub-hosted CI builds the kernel profiles (K0/A1/A2/T1) and records their inputs; see [A5 kernel CI](docs/A5_KERNEL_CI.md) and [build notes](docs/BUILD.md). The BOOT repack, flash and readback route, and the rollback reference, are in [RECOVERY_FIRST.md §6](docs/RECOVERY_FIRST.md#6-install-a-new-kernel-through-twrp). `tools/build-a5-host-kernel.sh` is the historical exact-pin builder used for the original reference Image. Flashing is always the device owner's decision.

This public repository is a curated release of our private development repository; see [provenance](docs/PROVENANCE.md#public-release).
