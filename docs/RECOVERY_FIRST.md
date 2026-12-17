# Galaxy A5 recovery-first bring-up

This records the successful development route on our SM-A520W, and explains how to reproduce it without repeatedly replacing recovery. Other models and firmware revisions have not been tested. Read the [hardware notes](HARDWARE_PORTABILITY.md) first.

## Current state (2026-12-09)

On our unit, stages 1–3 and the first native boot are done. Ordinary kernel work is **§6 only**: install a new kernel into BOOT through TWRP, then boot once and validate.

- **Recovery:** TWRP stays in RECOVERY. It is never overwritten.
- **Host OS:** the native Linux host runs from the existing Linux filesystem on the **internal eMMC**. The SD-root host in §5 and [SD_ROOT.md](SD_ROOT.md) is the original bring-up route, kept as history and for porting.
- **Removable SD:** on our unit it now holds guest workloads and their evidence, so kernel work never touches it.
- **Accepted kernel:** R5-007 (2026-11-28).
  - Image `1fd0bcc493c9159855ad33a929b666b939077c84abc8e994c99b9d60dbce1a79`;
  - BOOT package `93f23e55ccb5daf330f2ae64e1bda675a3b45767b7636b09633af6a21afb0cc7`, 17,391,648 bytes.
  
  This is the rollback package.
- **Candidate kernels:** CI artifacts K0, A1, A2 and T1 ([BUILD.md](BUILD.md#current-route-ci-built-kernels)). Each is unflashed until the owner authorizes that exact package.

## 1. Choose the right environment

There are three distinct environments. Never assume a command for one works in another.

| Environment | How to identify it | What to do here |
|---|---|---|
| Samsung Download Mode | USB download interface; Heimdall protocol, not an ADB shell | Initial recovery installation or an explicitly authorized emergency restoration only |
| TWRP recovery | ADB recovery shell; recovery UI | Inspect and back up partitions; prepare SD root; install a verified BOOT-only package; collect persistent logs |
| Native Linux host | Booted candidate kernel; SD root; native Linux userland | Run KVM tests, persist results, change only test workloads |

If TWRP already works, **do not use Odin or Heimdall for routine kernel or userspace iteration**. Do not overwrite RECOVERY with the experimental kernel. Leave TWRP available as a separate known-good recovery environment.

Our earlier supervisor repeatedly launched Heimdall writes when Download Mode enumerated. This was an actual development failure, not a theoretical concern. Its polling and automatic restart behavior had to be removed. A successful upload did not establish kernel entry. Repeated downloads were not a useful substitute for observing the boot process.

## 2. Initial checks and recovery

Use a single responsible operator for all physical actions. Back up personal data before unlocking or changing boot images. Use the owner's own matching stock firmware and a verified recovery route. Never change the partition table, bootloader, system or userdata as part of this workflow.

On the host, inspect existing processes before starting device work:

```sh
ps -eo pid,ppid,etime,args | grep -Ei '[h]eimdall|[o]din|[a]utoflash|[f]lash.*recovery'
systemctl list-units --all | grep -Ei 'heimdall|flash|samsung' || true
systemctl list-timers --all
tmux ls
adb devices -l
```

Also inspect the user's cron, relevant udev rules, and any tool servers or agents with write authority. Do not kill unrelated processes. If a device-writing service is active, identify its owner and stop/disarm that service before touching the phone. Do not create a replacement polling loop. A 12-hour orphan or a repeating USB trigger is not an acceptable test.

On the tested device, official TeamWin TWRP 3.7.0_9-0 for a5y17lte was installed once via Download Mode and then booted directly into recovery. Its independently recorded image SHA-256 was `d31e7f918be2eec9422044c65544b02696a836872fb663e778ff2aa28dd9439c`. [TeamWin image page](https://dl.twrp.me/a5y17lte/twrp-3.7.0_9-0-a5y17lte.img.html). This is a historical pin, not permission to install it on a different unit.

If TWRP is absent, follow the target-specific recovery installation instructions and obtain the owner's authorization. Unlocking can erase data. On this A5, the single authorized RECOVERY write used Heimdall with --no-reboot, then the operator transitioned directly to recovery using the hardware buttons (Volume Down + Power to black, immediately Volume Up + Home + Power). Do not boot stock Android first after installing custom recovery; it may restore stock recovery. A failed protocol handshake is not a signal to loop. A previous Heimdall action may have left the session dirty; re-enter Download Mode before a separately authorized action. ADB can contend for the USB interface; do not stop a shared ADB server without checking other connected devices.

## 3. Inspect TWRP, then save the original state

Commands below are examples for one explicitly selected, authorized phone. Set SERIAL to its actual ADB serial locally; do not publish it. Use one device only.

```sh
adb devices -l
adb -s "$SERIAL" get-state
adb -s "$SERIAL" shell 'id; getprop ro.product.model; cat /proc/partitions; cat /proc/mounts'
adb -s "$SERIAL" shell 'ls -l /dev/block/platform/*/by-name/BOOT /dev/block/platform/*/by-name/RECOVERY'
```

The expected state is a working recovery shell, not ordinary Download Mode. Check the model and physical partition mapping against the intended target. On the observed SM-A520W the BOOT symlink was /dev/block/platform/13540000.dwmmc0/by-name/BOOT, resolving to mmcblk0p10; RECOVERY was mmcblk0p11. These names are observations, not defaults for other hardware.

Read back the existing BOOT and RECOVERY into a new host evidence directory using a verified resolved path. For example, after verifying BOOT_LINK on this device:

```sh
mkdir -p receipts
adb -s "$SERIAL" exec-out "cat '$BOOT_LINK'" > receipts/boot-before.raw
sha256sum receipts/boot-before.raw
```

Check the size against the actual partition capacity and record the hash. Repeat read-only for RECOVERY; preserve a verified restorable backup and independently obtained stock firmware. Do not use a path from a different device. If readback is empty, truncated, or the mapping is uncertain, fix that first. Do not write partitions in order to diagnose the mapping.

## 4. Build the candidate offline

Current route: retrieve and verify the CI artifact for the chosen profile ([BUILD.md](BUILD.md#retrieve-and-verify-a-ci-kernel)); do not compile locally. For a first reproduction on new hardware, follow [BUILD.md](BUILD.md) for the pinned kernel, config and compiler. Keep the accepted kernel source unchanged for the first reproduction. Do not combine a new kernel, root filesystem, QEMU version and boot mechanism into an untraceable single experiment.

A raw Linux Image is not an Android boot image. The tested BOOT package contained the kernel, a custom initramfs, and the correct Canadian stock device-tree package. The observed geometry was:

| Field | SM-A520W accepted BOOT |
|---|---|
| Magic / page | ANDROID! / 2048 bytes |
| Kernel / ramdisk load address | 0x10008000 / 0x11000000 |
| Second / tags address | 0x10f00000 / 0x10000100 |
| Kernel size | 15,406,648 bytes |
| Ramdisk size | 1,018,708 bytes |
| DT size | 962,560 bytes |
| Command line | Empty (retain bootloader-provided parameters) |
| Complete image size | 17,391,648 bytes |
| BOOT partition readback size | 33,554,432 bytes |

The accepted package SHA-256 was `3d0727d0d2d2c8ab93810d90deec8fb5b256e42c180a443d3315849f1a131e81`. The image's kernel hash, initramfs hash and DT hash are in [the installation receipt](../evidence/SM-A520W/recovery-first-install-20261123.md).

When producing a package, compare the target's stock boot header, alignment, addresses, DT provenance and size. Validate the header digest over kernel, ramdisk, second and DT, including each component's little-endian 32-bit length. The earlier two-component digest and wrong-region DT were errors. Do not infer that stock authentication data can be generated, reused or required universally. No proprietary authentication block is supplied. Use a legitimate bootloader/recovery setup.

The exact original initramfs, installer update-binary, stock DT and complete boot package are not shipped in this source-only repository. This is a real input dependency, not an instruction to invent them. Obtain suitable lawful target-specific inputs, or stop at a precise missing-input report. The [initramfs design notes](SD_ROOT.md) describe how to construct an independent generic equivalent, which requires its own test.

## 5. Prepare the removable SD root

*Original bring-up route.* Our unit's host now runs from internal eMMC, and the SD card now holds guest workloads (see Current state). Keep this section for porting to a new unit.

Prepare a real ext4 partition on an external card, not a file containing an ext4 image. See [SD root notes](SD_ROOT.md) for marker, executable init, mount policy and logs. Identify the actual external card by its capacity, topology and owner confirmation; never assume a host /dev/sdX name. Keep the native root separate from the phone's internal storage.

The tested slot was /dev/block/mmcblk1p1 in both TWRP and the native kernel, and its sysfs removable value was **0** despite being a physical removable card. That is an observed quirk. Do not reject the identified SD slot merely because of this flag, and do not relax the check for every nonremovable disk.

TWRP can mount the prepared ext4 SD root and expose its files to ADB. On our device the mount was /external_sd. Verify the actual mount source and root marker before pushing or modifying files. Stage the guest payloads, tested QEMU binary with its runtime dependencies, capability probe and a finite runner. Record hashes before changing the boot selector; keep the previous selector as a backup. Sync before rebooting.

## 6. Install a new kernel: native Linux (qualified) or TWRP

Two qualified routes exist. One authorized write per package, one reboot per
package. No Download Mode, no automation, no retry.

- **Native Linux (qualified 2026-12-09/10, §6.2a).** The running kernel is
  resident in memory, so BOOT can be replaced directly from the native host
  root and verified by readback. Qualified on this unit across three writes
  (K0, T1, R5-007 rollback); whole-partition readback matched after each
  write, and the final rollback readback was byte-identical to the
  pre-series R5-007 state (`f048e55d...`). TWRP remains in RECOVERY as the
  recovery environment, not a mandatory step.
- **TWRP (§6.2).** The original route; R5-007 used it on 2026-11-28. Use it
  when the native host cannot boot, when recovering from a bad native write,
  or as independent confirmation.

### 6.1 Build the BOOT package: change the kernel bytes only

Start from the **accepted template**. That is the V0.6 eMMC BOOT image: 17,391,648 bytes, SHA-256 `bb52b1ab251386427eff9ecef60ec1bb9ec919ddc58b71ba7f8102d376922f9a`. The previous flashed package also works as a template.
1. Replace only the kernel component with the verified candidate Image. The candidate must have the same 15,406,648-byte size as the reference, or the header kernel size and page alignment must be recomputed. The CI T1 Image, run 48388507282, is exactly 15,406,648 bytes; check each candidate.
2. Recompute the Samsung header SHA-1 over all **four** components, each followed by its little-endian 32-bit length: kernel, ramdisk, second and DT.
3. Preserve these exactly, and record their hashes:
   - ramdisk `611f0146172642ca4ca5520c4e63a94014558035463427085b9140ef73e5031b`;
   - DTB `6901ad58956cdb46d1a53c0edf8ecda126f73f045a785d4da577e06be2b5014e`;
   - the empty second stage;
   - the `SEANDROIDENFORCE` trailer;
   - the header addresses and empty command line (table below).
4. Package `boot.img` in the BOOT-only ZIP layout below. Reuse the trusted updater-binary, SHA-256 `e4608d1bc7ce0d06bcb005d0c20fe077566713d9d5dd44f014ae1a0bfd9712cf`.
5. Run `unzip -t` on the ZIP, extract its `boot.img`, and `cmp` it against the prepared image.

Use [`tools/a5-boot/repack_boot.py`](../tools/a5-boot/README.md). It performs steps 1–5 with these checks built in, refuses anything else, and writes `REPACK_RECEIPT.json` with every input and output hash. Before its first production use, run its R5-007 replay test on the original files, which must reproduce `93f23e55…`.

### 6.2a Flash from native Linux, read back, boot once (qualified route)

Prerequisites: native host booted from the accepted kernel, root SSH access,
`tools/a5-boot/repack_boot.py` validated (Gate 1 replay), and the staged
`boot.img` hash-verified on the device. Confirm the model and that BOOT is
`/dev/mmcblk0p10` (33,554,432 bytes) before writing; never write RECOVERY.

1. **Back up the whole BOOT partition** and hash it (rollback copy, kept on
   the device and copied off-box).
2. Stage `boot.img` on the device; verify its SHA-256 and size equal the
   approved package. Owner approval is for that exact hash.
3. Write the image at offset 0 of BOOT, flush, and sync:

   ```sh
   # python3 sketch (no dd on the native root):
   #   f=open('/dev/mmcblk0p10','r+b',buffering=0); f.seek(0); f.write(img)
   #   f.flush(); os.fsync(f.fileno()); os.sync()
   ```

4. Read back the **whole** partition. Compare its first 17,391,648 bytes
   with `boot.img` byte for byte and record the whole-partition hash.
   Do not reboot on a mismatch: restore the §6.2a.1 backup by the same
   route, or recover via TWRP (§6.2).
5. Reboot **once** with `busybox reboot -f` (there is no `reboot` binary on
   this root, and plain `busybox reboot` is ignored by this init).
6. Run the §6.3 post-flash checks. If any fails, restore the previous
   accepted package (same route) and record both receipts.

### 6.2 Flash through TWRP, read back, boot once

1. Confirm recovery: `adb get-state` reports `recovery`, the model is SM-A520W, and BOOT resolves to the verified by-name link (§3).
2. **Back up the whole BOOT partition** before writing, and hash it.
3. Push the ZIP, compare the phone-side SHA-256, then run one `twrp install` (commands below).
4. Read back the **whole** partition. Compare its first 17,391,648 bytes with `boot.img` byte for byte (`cmp -n`, or the prefix check below).
5. Reboot normally **once**.

### 6.3 Post-flash checks (all required)

- `uname -a`: the version string and compiler identify the intended build. CI images report the CI Buildroot identifier, not Jarvis's.
- The host root is mounted from the internal eMMC partition, as before.
- `/dev/kvm` exists (character device 10:232). `/sys/module/kvm/parameters/a5_sip_exit_enabled` is present.
- The committed capability probe reports KVM API 12 and the cap1024 check passes (see `tests/src/kvm-capability-probe.c`).
- Your ordinary guest workload passes on the accepted profile.

If any check fails, flash the previous accepted package back with the same route used for the failed write (§6.2a or §6.2), and record both receipts.

### 6.4 Kernel A/B comparisons

Change one variable per flash. Use the same guest workload, run profile and measurement capture for every kernel, and finish on the reference kernel. The order for the current timer and tick work is: K0 (control, which must reproduce the accepted behaviour) → T1 → A1 → A2 → reference. Each flash is a separate owner authorization.

### 6.5 Package layout and the original first install

If the accepted native BOOT is already installed and no kernel change is wanted, skip this step. For a changed kernel, the route is a BOOT-only recovery ZIP containing:

```text
boot.img
META-INF/com/google/android/update-binary
META-INF/com/google/android/updater-script
```

The historical updater-script contained one partition-writing operation: package_extract_file of boot.img to the verified BOOT by-name path. It did not write RECOVERY, system, userdata or any other partition. Inspect the complete installer and obtain its update-binary from a trusted, license-compatible recovery toolchain; do not run an unexplained binary or assume the historical script provides a model assertion. Explicitly verify the target and package before using it.

After the owner approves this exact BOOT write, install once from TWRP. Example command sequence for an already verified local ZIP:

```sh
sha256sum "$ZIP"
adb -s "$SERIAL" push "$ZIP" /tmp/kvm-boot.zip
adb -s "$SERIAL" shell 'sha256sum /tmp/kvm-boot.zip'
# Compare the hash and confirm the one authorized BOOT-only write before proceeding.
adb -s "$SERIAL" shell 'twrp install /tmp/kvm-boot.zip'
```

Save install stdout/stderr and the return code. Do not retry automatically. A successful installation message is a write receipt, not boot acceptance. Read BOOT back using the same checked link as step 3, then compare the entire candidate file against the readback prefix:

```sh
adb -s "$SERIAL" exec-out "cat '$BOOT_LINK'" > receipts/boot-after.raw
python3 - "$IMAGE" receipts/boot-after.raw <<'PY'
import pathlib, sys
image, readback = (pathlib.Path(p).read_bytes() for p in sys.argv[1:])
assert len(readback) >= len(image), "short readback"
assert readback[:len(image)] == image, "BOOT readback differs"
print("BOOT_IMAGE_PREFIX_MATCH")
PY
```

On our unit the accepted installer finished with INSTALL_RC=0 at 15:26:20 local on 2026-11-23, about one second after it began. The entire 17,391,648-byte candidate matched the BOOT readback prefix. This confirms the write; subsequent native boot and KVM receipts confirm execution.

## 7. Boot once, observe, return to recovery

For the current eMMC-hosted host, use the §6.3 checks. The SD-root flow below is the original bring-up. With the verified SD root and its one-shot selector ready, request one normal boot from TWRP. On our headless host, ADB did not remain available during the native kernel run. Do not mistake the expected disappearance of ADB or an unchanged splash screen for a hang.

Set a bounded test duration; record when the boot started. After completion or the defined observation deadline, return to TWRP using the operator's hardware-button recovery route. Do not automatically flash anything. Recover the SD logs, any available pstore/last_kmsg, and TWRP logs before another boot. Copy them into a new host receipt directory and hash them. Missing logs mean insufficient evidence, not necessarily bootloader rejection.

Use the following classification in order:

| First absent or failing witness | Investigate next |
|---|---|
| No evidence of kernel entry | Boot packaging, bootloader state, early console/pstore; no unique diagnosis yet |
| Kernel log exists, no root verification | SD device/partition, ext4 mount, marker and executable init |
| Root verified, no root-entry marker | BusyBox switch_root, moved mounts, executable interpreter, PID 1 |
| Root entry, no /dev/kvm | EL2/KVM initialization and kernel log; not the installer |
| /dev/kvm exists, QEMU refuses startup | KVM API/capabilities, exact QEMU binary and runtime closure |
| VM starts, no guest witness | Guest loader/EL1 exception, VGIC, KVM exits; separate UART and trace |
| Guest witness but failed timer/crypto/IRQ check | The corresponding independent test lane; preserve all other results |

Once native BOOT works, leave it installed. Every QEMU, guest, library and runner iteration should happen on the SD root through TWRP, unless the kernel source actually needs a change. This is the principal lesson from the original bring-up.

## 8. Validate and iterate

Use the [build and validation commands](BUILD.md) and the [skill](../SKILL.md). If a lane fails, inspect that lane's actual first error. No TCG substitute for physical KVM acceptance. Keep the previous working boot selector and install receipts. Roll back an SD-only change by restoring its saved selector, not by reflashing the phone.

Do not run repeated download/flash/reboot sequences. A failed stage should produce a bounded diagnostic or an explicit missing prerequisite, followed by a new experiment that addresses it.
