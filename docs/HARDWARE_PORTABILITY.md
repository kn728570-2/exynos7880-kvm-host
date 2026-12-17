# Hardware compatibility and porting boundaries

## Evidence labels

- OBSERVED: directly measured on a physical device with a preserved receipt.
- SOURCE: visible in the pinned code/configuration or recorded artifact.
- INFERENCE: engineering explanation consistent with the evidence; not independently demonstrated.
- NOT TESTED: no physical acceptance receipt for this device or feature.

## Device matrix

| Device / configuration | Status | Evidence or expected adaptation |
|---|---|---|
| Galaxy A5 (2017), SM-A520W, Canadian variant, Exynos 7880 | OBSERVED | Eight bare-metal single-vCPU lanes on 2026-11-23; four-vCPU Debian 6.12 initramfs and eMMC-only host boot on 2026-11-24. Original accepted Image hash in evidence; later packaging differs. Preflight identified firmware build R16NW.A520WVLSECTJ1. |
| Another SM-A520W with matching firmware and board revision | NOT TESTED | Likely the closest reproduction target; compare actual firmware, DT, boot format and monitor behavior before assuming compatibility. |
| SM-A520W with different firmware revision | NOT TESTED | Same model is not proof of same monitor behavior. |
| European Galaxy A5 / SM-A520F-family variant | NOT TESTED | Candidate for porting if Exynos 7880 and firmware ABI match. Use the target's own verified device-tree and boot packaging. No Canadian image compatibility claim. |
| Other Exynos 7880 devices | NOT TESTED | Shared SoC may make core KVM changes relevant, but firmware, DT and board-specific host drivers require evaluation. |
| Exynos 7870 | REFERENCE ONLY | Existing independent reference project; this repository does not claim a new physical validation of it. |
| Other SoCs, regional variants with different silicon | NOT TESTED | Do not assume the platform-specific handover applies. |

The Canadian stock device-tree package used in the accepted development path was 962,560 bytes, SHA-256 6901ad58956cdb46d1a53c0edf8ecda126f73f045a785d4da577e06be2b5014e. An earlier 976,896-byte EUR device-tree package was rejected as the Canadian source. Package size and hash are provenance checks, not sufficient evidence of board compatibility. No stock package or proprietary image is distributed here.

## What to establish on another unit

Before attempting a boot, establish the exact model, SoC, board and firmware revision, locally obtained stock boot format, applicable DT and verified recovery route. Compare the target's own boot image header, alignment, DT package and partition capacity; do not reuse another region's package by name alone. Bootloader unlocking can erase data. Only use a device you control and avoid relying on this repository as a flash guide.

Build the pinned source and verify configuration/hash; adapt board-specific host drivers only where evidence requires. The original build was Linux 3.18.140 with the GCC 6.4.0 Buildroot toolchain; the source delta is independent of any proprietary application. Establish host Linux boot separately from KVM, then capture kernel version, CPU feature information and /dev/kvm API/capability probe.

For runtime validation, start with the same generic one-vCPU payloads and compare their raw registers, typed VGIC trace, interrupt-handler memory witnesses and crypto vectors. Use KVM only for physical acceptance. Capture actual counter frequency; the tested device reported CNTFRQ_EL0=0 and the bare-metal guest used a 26 MHz platform reference, not a universal constant. On this same handset the later four-vCPU Debian Linux test succeeded with an explicit 26 MHz DT timer property. If a target reports a different value, record it rather than forcing the tested reference.

Advance to multiple virtual CPUs and Linux initramfs userspace using the separate [SMP test](SMP.md); storage/network devices, full disk-backed Linux boot, sustained timer delivery and suspend/resume remain separate milestones. A passed compile, boot banner, /dev/kvm node or preinit message alone is insufficient to establish KVM execution.

## Evidence to attach

Report model/firmware revision (omit serials, IMEI, account identifiers and credentials), source pin, config/image/QEMU hashes, exact command, raw capability output, guest UART and trace receipts, PASS/FAIL/NOT_EXECUTED for each lane, and the earliest failure when applicable. Keep observations separate from proposed changes. An untested model must not be listed as supported.

## Boot packaging observations from development

The development packaging receipt used legacy ANDROID! boot format, 2,048-byte page alignment, a nonzero device-tree payload size and a 15,406,648-byte kernel. Offline checks of the earlier packer found an incomplete header digest and a command-line override that could discard bootloader-provided logging parameters. The corrected packer validated the header, component lengths and alignment, device-tree provenance and payload budget against stock geometry. These are packaging findings, not evidence that the same container can boot every firmware revision.

The physical acceptance path used a device-specific boot package, an initramfs handoff and a prepared removable SD-root Linux environment. A kernel splash is not proof that Linux booted; an absent log does not uniquely identify a bootloader rejection. Distinguish boot packaging, early kernel boot, root filesystem handoff, KVM registration and successful guest execution by their own receipts. Do not transplant stock authentication blocks or distribute vendor keys, certificates or firmware.

For another regional variant, first establish its own packaging geometry and device-tree provenance. There is no validated European boot package here. A port may require no change to the core KVM source, or may require platform changes; the present evidence does not distinguish those cases.
