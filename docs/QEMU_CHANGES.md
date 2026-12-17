# Annotated QEMU compatibility changes

The host's measured KVM_CAP_IOEVENTFD (36), KVM_CAP_IRQFD (32), and KVM_CAP_ARM_USER_IRQ (144) values are all zero. A successful KVM_CREATE_DEVICE for VGICv2 (type 5, test=0, rc=0) was recorded. These results apply to the tested legacy kernel, not to all Exynos hardware or other Linux versions.

## Patch 1: optional IOEVENTFD

[0001-optional-ioeventfd.patch](../qemu/patches/0001-optional-ioeventfd.patch) restores runtime capability checks for IOEVENTFD and IOEVENTFD_ANY_LENGTH rather than requiring both at initialization. It conditionally registers memory-listener eventfd operations, gates virtio fast paths, restores userspace eventfd dispatch when binding is unavailable, and adjusts virtio-PCI wildcard notification sizes. Changes also touch PCI testdev, s390x virtio-ccw and vhost-user.

**Reason:** allow a legacy host to use ordinary MMIO exits instead of requiring an optional accelerated notification path. The AArch64 bare-metal validation exercised ordinary MMIO, not every affected device/backend or architecture. Performance and non-ARM behavior require upstream review.

## Patch 2: optional IRQFD

[0002-optional-irqfd.patch](../qemu/patches/0002-optional-irqfd.patch) restores the runtime IRQFD capability flag, removes the fatal initialization requirement, refuses an unsupported IRQFD call with ENOSYS, and gates IRQFD/MSI assumptions in affected architecture code.

**Reason:** in-kernel VGIC does not imply IRQFD is available. The accepted guest ordinary SPI 33 used KVM_IRQ_LINE, with a guest handler-owned count of one. No IRQFD calls were recorded. Userspace GIC is not a substitute on this host because ARM_USER_IRQ is absent. ITS/MSI, RISC-V and other interrupt configurations were not physically tested.

## Patch 3: typed device trace

[0003-trace-vgic-device-type.patch](../qemu/patches/0003-trace-vgic-device-type.patch) adds tracing immediately after KVM_CREATE_DEVICE, including type, test flag, return code and fd. It does not implement a new interrupt path. The trace distinguishes actual device creation from a capability probe.

## Patch 4: early PSCI secondary power-off (candidate)

[0004-early-psci-secondary-poweroff.patch](../qemu/patches/0004-early-psci-secondary-poweroff.patch) sets the secondary CPU start-powered-off property before CPU realization on KVM virt machines with PSCI enabled. On the tested host KVM_CAP_ARM_PSCI_0_2=1 and KVM_CAP_MP_STATE=0. The initial KVM_ARM_VCPU_INIT feature mask captures the power-off property; a later property change cannot be synchronized using the unavailable MP-state interface. The prior Linux guest brought only CPU0 online (secondary boot -22); the corrected downstream build brought all four online. No PSCI result is fabricated.

The patch applies to the generic 10.0.2 compatibility tree with zero fuzz (line offset only). The physical run used a downstream build with unrelated changes; the isolated generic four-patch binary has not yet been rebuilt or physically tested. Review firmware-boot PSCI conduit changes, reset, migration and modern KVM before treating this as a general fix. See [SMP evidence](../evidence/SM-A520W/smp-20261124.md). This is a downstream review candidate, not an upstream-ready submission; see CONTRIBUTING.md.

## Testing scope

Original single-vCPU validation: QEMU 10.0.2 with the first three patches. Later four-vCPU validation used a downstream 10.0.2 build containing the early PSCI change. The bare-metal guest used virt, GIC version 2, host CPU, KVM acceleration, 128 MiB and one vCPU. This is not a claim that a current stock QEMU build or any other architecture is compatible. Prefer a separate QEMU upstream discussion and capability-matrix testing; these are generic compatibility changes, not a requirement for modern KVM hosts that already implement the necessary facilities.
