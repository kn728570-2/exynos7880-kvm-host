# A5 BOOT repack (kernel-only)

`repack_boot.py` produces the BOOT package for a new host kernel, following [RECOVERY_FIRST.md §6.1](../../docs/RECOVERY_FIRST.md#61-build-the-boot-package-change-the-kernel-bytes-only). It changes only the kernel bytes in the accepted template, plus the header kernel size and the four-component header SHA-1. It is build-only: it never talks to a device.

```sh
# Inspect any boot image: header, component hashes, digest check.
python3 tools/a5-boot/repack_boot.py inspect boot.img

# Repack a verified CI Image into the accepted template, plus the BOOT-only ZIP.
python3 tools/a5-boot/repack_boot.py repack \
  --template /path/boot-a5-v0.6-correct-header-20261124.img \
  --image k-T1/Image \
  --source-zip /path/A5-STAGE2-BOOT-only.zip \
  --out /new/dir/T1-boot
```

Output: `boot.img`, `kvm-boot.zip` (when `--source-zip` is given) and `REPACK_RECEIPT.json`, which records every input and output hash, the header digest, `layout_changed`, `reproduces_r5_007` and `flashed: false`.

**Refusals (exit 2, nothing written):**
- the template's own header digest does not verify;
- the template differs from the accepted R5-007 pins in [accepted_pins.json](accepted_pins.json) (addresses, empty command line, ramdisk, DT, second, trailer); use `--allow-other-template` for any other unit;
- the candidate is not an ARM64 Image;
- the output does not fit the BOOT partition;
- the output directory already exists;
- the source ZIP has extra files or an untrusted update-binary;
- the updater-script contains anything other than allowlisted functions and exactly one write, `boot.img` to a `by-name/BOOT` path.

The output is checked to differ from the template only in kernel bytes, kernel size and id. The ZIP is deterministic, integrity-tested, and its `boot.img` is compared with the prepared image.

**Validation against the real R5-007 bytes.** The originals are not in Git. On a host that has them, run:

```sh
A5_BOOT_TEMPLATE=/path/boot-a5-v0.6-correct-header-20261124.img \
A5_BOOT_REFERENCE_IMAGE=/path/r5-007/Image \
A5_BOOT_SOURCE_ZIP=/path/A5-STAGE2-BOOT-only.zip \
python3 tools/a5-boot/test_repack_boot.py -v
```

`R5007Replay` must reproduce the flashed `boot.img` (`93f23e55…`, 17,391,648 bytes) and header SHA-1 `08e4d57c…`. Until that has passed once on real files, treat the tool's output as unvalidated. Its own template-digest check is the first real-byte test. The R5-007 ZIP hash is not expected to match, because the tool writes the ZIP deterministically with different timestamps.

Flashing remains an owner-authorized, single TWRP install with whole-partition readback (§6.2).
