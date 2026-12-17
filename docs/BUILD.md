# Candidate build and validation

## Current route: CI-built kernels

Host kernels are built by the `A5 host kernel profiles` workflow ([A5_KERNEL_CI.md](A5_KERNEL_CI.md)). It runs on pushes to `main` or `ci/a5-kernel-profiles-20261209` that touch `kernel/**`, `tools/a5-ci/**` or the workflow, and on manual dispatch. Each profile has an exact input key. A matching artifact from a trusted run is reused; only a miss compiles.

| Profile | Definition |
|---|---|
| K0 | `kernel/profiles/K0.json`: accepted config bytes, patches 0001–0003 |
| A1, A2 | `kernel/profiles/A1.json`, `A2.json`: declared Kconfig changes only, validated by `tools/a5-ci/profile.py` |
| T1 | `kernel/profiles/T1.json` + `kernel/variants/T1/` patch; built by `tools/a5-ci/build_variant.sh`, derived from `build.sh` |

Artifacts are kept for 30 days. Once one expires, the next run of that profile compiles it again.

### Retrieve and verify a CI kernel

```sh
gh run download <run-id> --repo kn728570-2/exynos7880-kvm --name a5-kernel-<PROFILE>-<key> --dir k-<PROFILE>
cd k-<PROFILE>
sha256sum -c artifact.sha256          # every file in the receipt
cat profile.txt input-key.txt terminal.txt   # profile, exact key, KERNEL_BUILD_RC=0
grep -E 'FLASHED|VARIANT' inputs.txt  # FLASHED=0: build-only
sha256sum Image
```

`config-diff.json` must list only the profile's declared changes; it is empty for K0 and T1. `final.config` must equal `kernel/configs/SM-A520W.accepted.config` for K0 and T1. `applied.diff` is the complete source delta from the donor. Use the Image only through the flashing procedure in [RECOVERY_FIRST.md §6](RECOVERY_FIRST.md#6-install-a-new-kernel-through-twrp). A verified artifact is still an unflashed candidate.

### Adding a variant without recompiling the others

A Kconfig-only change is a new profile JSON. A source change follows T1:
- put the patch under `kernel/variants/<name>/`;
- extend `tools/a5-ci/derive_variant.py`, regenerate `build_variant.sh` and run `python3 tools/a5-ci/test_variant.py`;
- add the profile to the workflow and to `tools/a5-ci/key.sh`.

Do not modify `build.sh`, `profile.py`, `toolchain.env`, `kernel/patches/*.patch` or the accepted config for a variant: they are inputs to every profile's key.

## Manual reproduction (second host or historical)

The commands below reproduce the build by hand. Use them only for an independent rebuild or an explicit owner order, and record the result as a separate build. `tools/build-a5-host-kernel.sh` is the pinned Jarvis wrapper for the same sequence. Kernel source must be at the exact commit in PROVENANCE.md. From the parent directory containing this repository and kernel-src:

```sh
git clone https://github.com/Exynos7880-Linux/android_kernel_samsung_universal7880.git kernel-src
git -C kernel-src checkout --detach 93a78c2ff693ca58df00c1b50b07f1ea9eb06840
git -C kernel-src apply --check ../exynos7880-kvm/kernel/patches/0001-exynos7880-kvm.patch
git -C kernel-src apply ../exynos7880-kvm/kernel/patches/0001-exynos7880-kvm.patch
git -C kernel-src apply --check ../exynos7880-kvm/kernel/patches/0002-arm64-kvm-skip-smc-after-trap.patch
git -C kernel-src apply ../exynos7880-kvm/kernel/patches/0002-arm64-kvm-skip-smc-after-trap.patch
git -C kernel-src apply --check ../exynos7880-kvm/kernel/patches/0003-a5-sip-readonly-exit.patch
git -C kernel-src apply ../exynos7880-kvm/kernel/patches/0003-a5-sip-readonly-exit.patch
cp exynos7880-kvm/kernel/configs/SM-A520W.accepted.config kernel-src/.config
# Put the GCC 6.4.0 Buildroot toolchain on PATH.
make -C kernel-src ARCH=arm64 CROSS_COMPILE=aarch64-buildroot-linux-gnu- HOSTCC=gcc CCACHE= -j4 KCFLAGS="-Os" Image
```

The flashed physical reference (R5-007, Image SHA-256 `1fd0bcc493c9159855ad33a929b666b939077c84abc8e994c99b9d60dbce1a79`) was built this way on Jarvis from `2db8eae6`. Earlier, the extracted series was independently rebuilt on a second host with the exact accepted configuration and GCC 6.4.0. The original command reached the final drivers link before exhausting temporary storage; a clean retry with KCFLAGS="-Os -g0" KAFLAGS="-g0" produced a complete ARM64 Image in 162.833 seconds. See [independent rebuild evidence](../evidence/SM-A520W/independent-source-rebuild-20261123.json). That second-host Image was not hardware-tested. The original single-vCPU physical test used a device-specific boot package and an SD-root Linux host. The current host runs from internal eMMC (see [RECOVERY_FIRST.md](RECOVERY_FIRST.md)). No universal flash procedure is asserted.

For QEMU acquire the official 10.0.2 archive and verify the hash in PROVENANCE.md. Apply the first three patches in order with patch -p1 for the original single-vCPU tests; patch 4 is the candidate multicore correction, build aarch64-softmmu with KVM and log tracing. Accepted configure options included --target-list=aarch64-softmmu --cross-prefix=aarch64-linux-gnu- --disable-werror --disable-docs --disable-gtk --disable-sdl --disable-vnc --disable-tools --disable-capstone --disable-slirp --disable-bzip2.

From this repository root on a build host with AArch64 GNU compiler and binutils:

```sh
mkdir -p tests/bin tests/disasm
bash tests/src/build.sh
bash tests/src/build_crypto.sh
```

Sealed vectors are provided. To regenerate, copy the scalar generator into a separate directory without existing generated files. On an already-running authorized ARM64 KVM host, run each payload independently, e.g.:

```sh
mkdir -p results/timer
timeout 10 qemu-system-aarch64 \
 -machine virt,gic-version=2 -cpu host -accel kvm \
 -m 128 -smp 1 -nodefaults -display none -monitor none -no-reboot \
 -serial file:results/timer/guest-uart.log \
 -trace events=tests/src/qemu-trace.events,file=results/timer/qemu-trace.log \
 -kernel tests/bin/timer.bin >results/timer/qemu-stdout.log 2>results/timer/qemu-stderr.log
```

The guest waits after reporting. Timeout alone is not acceptance. Check exact UART marker, guest memory witness, typed VGIC creation and KVM exit trace. Repeat with counter, irq, crypto_aes, crypto_sha, crypto_pmull, crypto_combined and crypto_negative. Compile and run the capability probe on the KVM host. The raw CNTFRQ_EL0 is zero on the accepted device; the bare-metal timer uses the 26 MHz reference, not a fabricated register value. TCG preflight does not establish physical acceptance.

## Multicore Linux candidate

See [SMP.md](SMP.md) for the separate four-vCPU test, platform timer DT adjustment, candidate patch and acceptance boundaries. The original three-patch single-vCPU result remains unchanged.
