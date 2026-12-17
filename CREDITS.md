# Credits

- Samsung and Linux kernel contributors: original Exynos kernel and ARM KVM.
- [Exynos7880-Linux/android_kernel_samsung_universal7880](https://github.com/Exynos7880-Linux/android_kernel_samsung_universal7880): native Linux baseline, commit 93a78c2ff693ca58df00c1b50b07f1ea9eb06840.
- [sleirsgoevy/exynos-kvm-patch](https://github.com/sleirsgoevy/exynos-kvm-patch): original Exynos 7870 EL2/KVM reference, commit 59d6853d58f1a99bf432a78fc7443a7df458ca8f; reference patch SHA-256 2cf14222ecd99cb5d8fde54767619f6b1724599133d99886cf54d6578c869f4e.
- QEMU contributors: QEMU 10.0.2 and the older eventfd/irqfd paths restored by the companion patches.
- Marc Zyngier, upstream Linux commit f5115e8869e1dfafac0e414b4f1664f3a84a4683 (arm64: KVM: Increment PC after handling an SMC trap); Exynos 7880 backport by project contributors.
- Upstream arm64 KVM hypercall-exit ABI: Linux commit d824dff1919bbd523d4d5c860437d043c0ad121d (Oliver Upton); Exynos 7880 SiP-range opt-in exit adapted by project contributors.
- Project contributors: Exynos 7880 adaptation, integration and physical testing, 2026-11-23.

Preserve upstream notices and applicable licenses.

## Licensing note on the Exynos 7870 reference

sleirsgoevy/exynos-kvm-patch declares no license. As checked on 2026-12-17, it has no LICENSE or COPYING file, no license in the repository metadata and no license statement in its README. Its `kvm.patch` modifies Samsung's GPL-2.0 kernel sources. Our `kernel/patches/0001-exynos7880-kvm.patch` adapts that reference's EL2 initialization sequence to the Exynos 7880 (see [kernel notes](docs/KERNEL_CHANGES.md)). We credit the author, distribute our patches as modifications of GPL-2.0 kernel files under the repository's [GPL-2.0 license](LICENSE), and will replace or remove the derived portion if the author asks.
