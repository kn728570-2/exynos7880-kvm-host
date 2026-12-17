#!/bin/sh
# Generic adaptation of the four-vCPU physical acceptance fixture.
export PATH=/bin
B=/bin/busybox
$B mount -t proc proc /proc || exit 1
$B mount -t sysfs sysfs /sys || exit 1
$B mount -t devtmpfs devtmpfs /dev || exit 1
echo A5_LINUX_SMP_BEGIN
$B cat /proc/version
$B grep '^Features' /proc/cpuinfo
online=$($B cat /sys/devices/system/cpu/online)
echo "CPU_ONLINE=$online"
$B cat /proc/interrupts
rc=1
if [ "$online" = 0-3 ]; then
    rc=0
    for c in 0 1 2 3; do
        mask=$((1<<c))
        $B taskset "$mask" "$B" sh -c 'echo "SMP_WORKER_CPU_REQUEST=$1"; i=0; while [ "$i" -lt 2000 ]; do i=$((i+1)); done; echo "SMP_WORKER_COMPLETE=$1"' worker "$c" || rc=1
    done
fi
if [ "$rc" -eq 0 ]; then echo A5_FOUR_VCPU_LINUX_OK; else echo A5_FOUR_VCPU_LINUX_FAIL; fi
$B sync
$B poweroff -f
while :; do $B sleep 2; done
