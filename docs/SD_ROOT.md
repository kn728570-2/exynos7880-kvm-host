# Native Linux SD-root design

The physical host used an initramfs and an ext4 removable-card root, not a full Android installation. TWRP remained a separate recovery environment. The original root included application-specific files which are deliberately not part of this project. This document describes the generic equivalent to prepare; it is not a claim that a newly assembled generic root has already been physically validated.

## Required components

- An ARM64 Linux root filesystem with executables and their matching dynamic loader/libraries, or appropriate static binaries.
- An executable /init with an available interpreter. Check /bin/sh, /bin/bash, /bin/busybox and interpreter symlinks rather than assuming they exist.
- A unique, exact marker such as /etc/exynos7880-kvm-root containing a recorded string. The initramfs and SD root must agree on its path and value.
- /dev, /proc, /sys, /tmp, /var/log, and a known test directory; usable ARM64 QEMU and its dependencies; the supplied guest payloads, trace event list and capability probe.
- A boot selector which selects a single finite test, logs its identity and captures output persistently. PID 1 must remain alive after its child exits; do not make a finite test the only PID 1 process.

For a fresh ext4 card, prefer features supported by the old 3.18 kernel. The development root image was created with 4096-byte blocks, 256-byte inodes and modern 64bit, metadata_csum and orphan_file features disabled. Confirm compatibility locally and check the filesystem offline before mounting it. Format only a positively identified, owner-approved external target; no blind dd, mkfs, or internal-storage operations.

## Initramfs construction

The working development initramfs had static ARM64 BusyBox and executable /init. Create /bin, /sbin, /usr/bin, /usr/sbin, /dev, /proc, /sys, /tmp and /newroot. BusyBox --install -s needs the applet destination directories. A previous image lacked them and could not find switch_root; a direct call to /bin/busybox switch_root avoids relying on the symlink.

The initramfs should perform the following in this order:

1. Mount devtmpfs, proc and sysfs. Log kernel entry to /dev/kmsg and an accumulated local log.
2. Discover only verified removable candidates. On the tested A5, /dev/mmcblk1p1 reports removable=0; permit this exact slot only after identifying it as the external card. Never generalize that exception to internal disks. Retry discovery for a bounded interval, not forever.
3. Mount the candidate ext4 root read-only. Check the exact marker and executable /init. On failure, unmount it and log the reason. No automatic repair or formatting.
4. On success, remount the verified root read-write, persist the accumulated boot log in /var/log, record ROOT_VERIFIED, then sync. Failure to remount or persist logs should be reported.
5. Move /dev, /proc and /sys into the root and invoke the BusyBox switch_root applet directly as PID 1. Preserve a bounded diagnostic/recovery path on failure.
6. The root's /init captures a root-entry marker, uptime, uname, cmdline, mounts and kernel ring before running any guest. Run a child process for the finite test, sync the logs and keep PID 1 alive. Do not rely on a display console or ADB inside the native kernel.

The original build used a deterministic newc cpio archive with sorted entries, fixed metadata timestamp, numeric root ownership and gzip -n. For an already prepared, verified initramfs staging directory:

```sh
# Run from the host; STAGE is a fresh dedicated staging directory.
# OUT must be an absolute path outside STAGE.
find "$STAGE" -exec touch -h -d '2026-11-21T00:00:00Z' {} +
(cd "$STAGE" && LC_ALL=C find . -print0 | sort -z |
 cpio --null -o --format=newc --owner=0:0 --reproducible |
 gzip -9n > "$OUT")
sha256sum "$OUT"
```

Inspect the archive listing, executable modes, architecture and interpreter. The timestamp controls the external initramfs, not the separate default CPIO embedded in the kernel Image. Use your own target-specific boot packaging. No proprietary inputs are supplied.

## SD-only iteration

When TWRP is running, use the selected serial and inspect the mount:

```sh
adb -s "$SERIAL" shell 'cat /proc/mounts; cat /proc/partitions'
```

On our phone /external_sd referred to the external ext4 partition. Confirm the exact marker and mount source before staging. Make a backup of the selector and use an atomic rename after copying and hashing a new selector; never replace a working selector with a half-written file. Place logs in a new unique directory for every run. After sync, boot once into the existing native kernel, let the finite test complete, then return to recovery and collect the logs with adb pull. No new kernel installation is required for these changes.

See [RECOVERY_FIRST.md](RECOVERY_FIRST.md) for the evidence ladder and [BUILD.md](BUILD.md) for exact guest test commands.

## Later internal-root milestone

On the same SM-A520W a subsequent native host boot from a verified internal eMMC ext4 root succeeded without a card or USB tether. See [host evidence](../evidence/SM-A520W/host-20261124.md). The conservative generic procedure above remains SD-first. This is not authorization to format, repartition or write an internal partition. Internal-root migration needs independent backups, exact target identification and an owner-approved installation plan.
