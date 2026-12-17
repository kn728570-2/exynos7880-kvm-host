# Four-vCPU Linux guest candidate reproduction

This is a generic reproduction procedure derived from the observed physical run, not a completed standalone rerun. Start with an accepted native SM-A520W KVM host and QEMU 10.0.2 built with patches 1–4. The accepted host configuration limits KVM guests to four vCPUs. Obtain a lawful Debian ARM64 6.12.117 Image and a static AArch64 BusyBox including mount, taskset, sh and poweroff. Use a fresh directory and verify /dev/kvm and capabilities. Never modify the handset boot partition for this guest test.

From the repository root on a Linux build host, set absolute paths to your QEMU, guest Image and BusyBox. Use a fresh output directory:

```sh
mkdir -p smp-run/root/{bin,dev,proc,sys,tmp}
install -m 755 "$BUSYBOX" smp-run/root/bin/busybox
ln -s busybox smp-run/root/bin/sh
install -m 755 tests/src/smp-init.sh smp-run/root/init
(cd smp-run/root && find . -print0 | sort -z |
  cpio --null -o --format=newc --owner=0:0 --reproducible | gzip -n) > smp-run/initramfs.cpio.gz
"$QEMU" -machine virt,gic-version=2,dumpdtb=smp-run/base.dtb \
  -cpu host -accel kvm -m 512 -smp 4 -nodefaults -display none
cp smp-run/base.dtb smp-run/timer26.dtb
# This clock is specific to the measured platform. Do not override other hosts blindly.
fdtput -t u smp-run/timer26.dtb /timer clock-frequency 26000000
fdtget -t u smp-run/timer26.dtb /timer clock-frequency
sha256sum "$QEMU" "$GUEST_IMAGE" smp-run/initramfs.cpio.gz smp-run/timer26.dtb
```

The DT dump and launch must use matching machine/CPU/memory/SMP options. Dump on the actual KVM host; do not use a TCG CPU model to infer the KVM topology. Copy the generic initramfs to that host if built elsewhere. Run from a fresh test directory on the KVM host:

```sh
timeout -k 3 35 "$QEMU" -machine virt,gic-version=2,memory-backend=normal_ram \
  -object memory-backend-file,id=normal_ram,size=512M,mem-path=smp-run/normal_ram.img,share=on,prealloc=off \
  -cpu host -accel kvm -m 512 -smp 4 -nodefaults -display none -monitor none -no-reboot \
  -serial file:smp-run/guest-uart.log \
  -trace events=tests/src/qemu-trace.events,file=smp-run/qemu-trace.log \
  -kernel "$GUEST_IMAGE" -initrd smp-run/initramfs.cpio.gz -dtb smp-run/timer26.dtb \
  -append 'console=ttyAMA0 rdinit=/init panic=-1' \
  >smp-run/qemu-stdout.log 2>smp-run/qemu-stderr.log
rc=$?; printf 'QEMU_RC=%s\n' "$rc"
```

Require rc=0, actual KVM_RUN, in-kernel VGICv2 creation, CPU_ONLINE=0-3, four distinct worker completion markers, the generic A5_FOUR_VCPU_LINUX_OK marker, nonzero timer and rescheduling/function-call IPI counts on each vCPU, and guest power down. Do not count timeout or a boot banner as success. Preserve logs, hashes and first failure. Re-run the original three-patch baseline with identical fixture to establish the failure boundary if the host permits.

The observed physical run used a downstream QEMU with additional unrelated changes. This procedure and generic fixture have not yet been executed against a clean four-patch build. Do not describe them as accepted until a receipt exists. For broader compatibility, test modern KVM, firmware boot, reset and migration separately. See [physical evidence](../evidence/SM-A520W/smp-20261124.md).
