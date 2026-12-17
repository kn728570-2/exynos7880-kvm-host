# T1: virtual-timer mask restored (build-only A/B variant)

T1 is the accepted K0 kernel: same configuration bytes and patches 0001-0003. It adds one patch, [0004-kvm-arm-restore-vtimer-mask.patch](0004-kvm-arm-restore-vtimer-mask.patch). That patch restores the upstream `timer->cntv_ctl |= ARCH_TIMER_CTRL_IT_MASK;` in `kvm_timer_inject_irq()`; 0001 had commented it out.

**Question it answers.** Our main research guest, a multi-vCPU embedded Linux workload, takes about 78–90k virtual-timer interrupts per second per busy vCPU, and about 183k/s summed across vCPUs. A HZ=250 guest tick would give a few hundred per second. Without the mask, `kvm_timer_sync_hwstate()` passes its IMASK early-return. It then re-injects the same expiry on every guest exit until the guest reprograms CVAL. Guest counters can't tell that apart from a guest that really programs that rate. A host A/B can.

**Kept as in K0.** The 0001 `disable_percpu_irq`/`enable_percpu_irq(host_vtimer_irq)` change is unchanged, so only the mask differs.

**Risk.** 0001 removed the mask while bringing up the physical PPI 27 handler and memory witness (docs/KERNEL_CHANGES.md). A regression would show as a guest timer that stops after its first expiry: a hang at early boot, or no progress past the first `sleep`. Compare with K0 on the same guest workload.

**Scope.** Build-only. CI compiles it through `tools/a5-ci/build_variant.sh`, which `tools/a5-ci/derive_variant.py` generates from `build.sh` by exact anchored replacements and checks in CI. K0/A1/A2 input keys are unchanged, so their existing artifacts stay reusable. Flashing T1 is an owner decision.
