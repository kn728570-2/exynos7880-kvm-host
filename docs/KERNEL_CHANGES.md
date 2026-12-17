# Annotated kernel change inventory

The accepted base delta is [0001-exynos7880-kvm.patch](../kernel/patches/0001-exynos7880-kvm.patch); the SMC retry fix is [0002-arm64-kvm-skip-smc-after-trap.patch](../kernel/patches/0002-arm64-kvm-skip-smc-after-trap.patch); the opt-in Samsung SiP exit is [0003-a5-sip-readonly-exit.patch](../kernel/patches/0003-a5-sip-readonly-exit.patch). These annotations describe the actual source rather than modifying it. Each entry separates implementation from rationale and acceptance.

## SMC trap handling

| Source | Actual change | Rationale / limit |
|---|---|---|
| arch/arm64/kvm/handle_exit.c | The separate patch 0002 sets X0 to `~0UL`, then calls `kvm_skip_instr(vcpu, kvm_vcpu_trap_il_is32bit(vcpu))` before returning from `handle_smc()`. | Backport of Linux commit `f5115e8869e1dfafac0e414b4f1664f3a84a4683` by Marc Zyngier. Unlike HVC, an SMC trap's preferred return address is the SMC itself; advancing PC prevents an unsupported guest SMC from being re-executed forever. |
| arch/arm64/kvm/handle_exit.c, arch/arm/kvm/arm.c, include/uapi/linux/kvm.h, arch/arm64/include/uapi/asm/kvm.h, include/linux/kvm_host.h | Opt-in `KVM_CAP_ARM_A5_SIP_EXIT` (VM `KVM_ENABLE_CAP`, default off via module param `a5_sip_exit_enabled`). For the 21 finite contract SMC FIDs (clock/SiP, OP-TEE UID/bootstrap, OTP source and the R73 `0xb2`/`0x32` diagnostic families), `handle_smc()` advances PC exactly once and exits with `KVM_EXIT_HYPERCALL`, `hypercall.nr=FID`, `KVM_HYPERCALL_EXIT_SMC`. All other SMCs, PSCI and HVC keep their existing paths; nothing is forwarded to EL3. | Stage 2 tranche approved by manager disposition 7217920535. Read-only exit to userspace; QEMU supplies the reply via `SET_ONE_REG`. The exit set is the complete 21-FID B707 contract. QEMU's unchanged OG010 dispatcher validates and services each FID; unknown `0xb2`/`0x32` FIDs still fail closed in user space. This is transport coverage, not new secure services. |

## EL2 bootstrap and KVM initialization

| Source | Actual change | Rationale / limit |
|---|---|---|
| init/main.c | Calls preinit_hyp_mode() after mm_init() in early boot; compile-time error if TIMA_RKP and KVM coexist. | Exynos firmware handover must precede secondary-core initialization according to the reference. The compile-time guard is an implementation constraint, not proof that all vendor protections can safely be disabled. |
| init/Makefile | Links _vmm.o and vmm-kvm.o when CONFIG_KVM=y. | Connects the existing platform monitor wrapper to KVM initialization. |
| init/vmm-kvm.c | Introduces monitor handover, cache-cleaned parameter block, and off/try/force modes; force is default in the tested implementation. | Reference-derived platform-specific mechanism. A nonzero status may be logged and ignored in force mode. Do not interpret the return code alone as confirmed EL2 ownership. |
| arch/arm64/kvm/hyp-init.S | Replaces the stock HYP init entry/return sequence with the platform parameter handoff and firmware return; clears VTTBR_EL2. | Adapts KVM initialization to the firmware's calling convention. The reference was developed for Exynos 7870; general firmware compatibility is unproven. |
| arch/arm/kvm/arm.c | Splits early HYP setup from late KVM init; allocates a contiguous eight-page HYP stack block; creates HYP mappings; records preinit result; suppresses repeated per-core and CPU PM HYP reinitialization. | Boot-core-only handover and per-core stack replication are reference-derived assumptions. Single-vCPU operation is physically accepted; secondary-core behavior, power management and SMP have not been accepted. |
| arch/arm64/include/asm/virt.h | Extends is_hyp_mode_available() with the early handover flag. | The stock boot-mode test alone is insufficient for a host starting at EL1. Flag records software state, not an independent hardware witness. |

Build-only variant **T1** ([kernel/variants/T1](../kernel/variants/T1/README.md)) restores the `ARCH_TIMER_CTRL_IT_MASK` statement that 0001 comments out in `virt/kvm/arm/arch_timer.c`. It tests whether the missing mask causes repeated virtual-timer injection; it is not part of the accepted kernel.

### Important annotation corrections

The accepted snapshot retains historical comments describing the handover as corroborated or never fatal. Those comments are stronger than the code supports. In force mode, a nonzero monitor status does not stop the path, and the early vector HVC check is deliberately absent. A firmware call can hang, or a later HVC can fault. A successful preinit log is not acceptance. The physical KVM_RUN and guest execution witnesses are the evidence of working EL2 on the tested unit.

The EL2/EL3 feature check is a CPU feature gate; it does not certify the monitor ABI or firmware behavior. The off/try modes exist in the source; do not treat them as universally validated recovery modes. Do not infer safe suspend/resume or host CPU hotplug from the skipped notifiers.

## Guest register and timer compatibility

| Source | Actual change | Scope |
|---|---|---|
| arch/arm64/kvm/guest.c | Reads ID_AA64PFR0_EL1 through read_system_reg, adds cpufeature header. | Adapts a register access to this kernel's helpers. AArch32 guest execution not tested. |
| arch/arm64/kvm/sys_regs.c | Adds PMCCFILTR_EL0 descriptor with read-as-zero/write-ignore semantics. | Specific compatibility behavior; full PMU support not claimed. |
| virt/kvm/arm/arch_timer.c | Does not set the guest virtual timer mask during injection; disables/re-enables the host per-CPU virtual timer IRQ in sync path. | Physical PPI 27 handler and memory witness passed. General timer workload correctness, repeated interrupts, SMP and PM transitions remain to be tested. |

## Configuration and host integration

The accepted configuration enables CONFIG_KVM, CONFIG_KVM_ARM_HOST, CONFIG_KVM_ARM_VGIC, CONFIG_KVM_ARM_TIMER, CONFIG_VIRTUALIZATION, CONFIG_KVM_MMIO, CONFIG_EVENTFD, CONFIG_ARM_ARCH_TIMER, CONFIG_ARM_GIC, CONFIG_ARM_GIC_V3 and CONFIG_SMP. CONFIG_NR_CPUS=8 and CONFIG_KVM_ARM_MAX_VCPUS=4 are configured ceilings, not proof of eight online host cores or four working virtual CPUs. CONFIG_EVENTFD=y does not establish KVM_CAP_IOEVENTFD or KVM_CAP_IRQFD; both measured zero.

CONFIG_TIMA is unset (CONFIG_TIMA_LKMAUTH=y is retained); CONFIG_EXYNOS_CPU_HOTPLUG is unset. The latter is introduced in drivers/soc/samsung/Kconfig, selected in its Makefile, and guarded in drivers/base/core.c and include/soc/samsung/exynos-cpu_hotplug.h with stubs when disabled. The source's stated motivation is CPU availability under KVM; isolated necessity and SMP remain untested. Keep security implications and CPU power/thermal behavior in scope when reviewing it.

The host includes initrd, devtmpfs and ext4 support. These are native Linux host environment choices, not necessary KVM ABI capabilities.

## Ancillary changes in the accepted snapshot

| File | Change | Classification |
|---|---|---|
| drivers/base/firmware_class.c | Adds /lib/firmware/postmarketos to firmware search paths | Host integration; not demonstrated necessary for KVM |
| drivers/ccic/s2mu004-usbpd.c | Includes battery_notifier.h | Build integration; not demonstrated necessary for KVM |
| net/ipv4/tcp_input.c | Removes conditional static linkage on tcp_enter_quickack_mode | Networking/build integration; not demonstrated necessary for KVM |

The independent build reproduced the accepted Image apart from metadata; it did not establish that every hunk is necessary. An upstream series should separate these ancillary changes, retest the reduced series and preserve the original acceptance evidence. No silently reduced patch is presented as tested.

## Review items

Scope platform-specific changes rather than altering general ARM KVM behavior on other SoCs; validate monitor error semantics and feature-field interpretation; review lifetime of HYP mappings and stacks; validate hotplug/PM and timer interrupt behavior; remove stale comments or dead code in a new revision only after evidence is preserved. These are proposed engineering improvements, not discovered failures in the accepted single-vCPU run.
