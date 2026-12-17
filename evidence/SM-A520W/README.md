# Physical evidence — 2026-11-23 and 2026-11-24

Eight single-vCPU lanes passed: counter, virtual timer PPI 27, ordinary SPI 33, AES, SHA-256, PMULL, combined crypto and undefined-instruction control. The JSON is an allow-listed extract; guest UART logs are preserved byte-for-byte and trace excerpts are selected, not complete raw traces. Trace counts come from the original acceptance.

KVM_CAP_IRQFD=0, KVM_CAP_IOEVENTFD=0, KVM_CAP_ARM_USER_IRQ=0. Typed trace confirms in-kernel VGICv2. Zero IRQFD calls. Raw CNTFRQ_EL0=0; bare-metal timer programming frequency=26 MHz, no DT override. ID_AA64ISAR0_EL1=0x11120.

These results apply to the original accepted build, not a new clean rebuild from this branch. The root SHA256SUMS.txt covers the imported payload, not subsequently written documentation.

## Independent build and comparison

- [Independent source rebuild](independent-source-rebuild-20261123.json)
- [Complete binary difference analysis and inherited modpost warning](binary-comparison-20261123.md)

These are build and comparison results, not a new physical run.

## Later physical acceptance

- [Four-vCPU Linux, PSCI, timer and IPI acceptance](smp-20261124.md), with an allow-listed UART extract.
- [Native eMMC host operation](host-20261124.md).

These are separate later observations, not an independent physical rerun of the reconstructed kernel Image or the standalone four-patch QEMU series.
