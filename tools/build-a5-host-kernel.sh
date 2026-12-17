#!/usr/bin/env bash
# Historical exact-pin builder. It fetches a commit from the private development
# repository and does not work from this public release; follow docs/BUILD.md instead.
# Reproduce the owner-tested A5 host kernel source candidate. Build only.
set -euo pipefail
umask 077
export LC_ALL=C
if [[ $# -lt 2 || $# -gt 3 ]]; then
    echo "usage: bash tools/build-a5-host-kernel.sh /absolute/new-workspace /absolute/bootlin/bin [jobs=4]" >&2
    exit 2
fi
work=$1
bin=$2
jobs=${3:-4}
[[ "$work" == /* && "$bin" == /* && "$jobs" =~ ^[1-9][0-9]*$ ]]
[[ ! -e "$work" && ! -L "$work" && -d "$(dirname "$work")" ]]
[[ "$(uname -m)" == x86_64 ]]
for cmd in git make gcc python3 sha256sum tee cmp file; do command -v "$cmd" >/dev/null; done
prefix="$bin/aarch64-buildroot-linux-gnu-"
[[ -x "${prefix}gcc" && -x "${prefix}ld" ]]
[[ "$("${prefix}gcc" -dumpmachine)" == aarch64-buildroot-linux-gnu ]]
"${prefix}gcc" -v 2>&1 | grep -F 'gcc version 6.4.0' >/dev/null
"${prefix}gcc" -v 2>&1 | grep -F 'Buildroot 2018.02-rc2' >/dev/null
# Do not stop or alter any other process, mount, or existing checkout.
if pgrep -f 'qemu-system-(aarch64|cris)' >/dev/null; then
    echo "BUILD_REFUSED: guest process on build host" >&2; exit 2
fi
mkdir -m 700 "$work"
mkdir -m 700 "$work/receipt" "$work/output"
exec > >(tee "$work/receipt/build.log") 2>&1
trap 'rc=$?; printf "KERNEL_BUILD_RC=%s\n" "$rc" > "$work/receipt/terminal.txt"; exit "$rc"' EXIT
df -h "$work"; free -h
patch_commit=2db8eae6122d241314054f1f47f15c8129035396
upstream_commit=93a78c2ff693ca58df00c1b50b07f1ea9eb06840
git clone --no-checkout --filter=blob:none --branch owner/a5-full-contract-kernel-20261128 \
    https://github.com/kn728570-2/exynos7880-kvm.git "$work/patches"
git -C "$work/patches" checkout --detach "$patch_commit"
[[ "$(git -C "$work/patches" rev-parse HEAD)" == "$patch_commit" ]]
git init "$work/kernel-src"
git -C "$work/kernel-src" remote add origin https://github.com/Exynos7880-Linux/android_kernel_samsung_universal7880.git
git -C "$work/kernel-src" fetch --depth=1 origin "$upstream_commit"
git -C "$work/kernel-src" checkout --detach FETCH_HEAD
[[ "$(git -C "$work/kernel-src" rev-parse HEAD)" == "$upstream_commit" ]]
[[ -z "$(git -C "$work/kernel-src" status --porcelain)" ]]
(
    cd "$work/patches"
    sha256sum -c SHA256SUMS.txt
)
printf '%s\n' "upstream=$upstream_commit" "patch_commit=$patch_commit" \
    "ARCH=arm64" "CROSS_COMPILE=$prefix" "HOSTCC=gcc" "CCACHE=" "KCFLAGS=-Os" "jobs=$jobs" \
    > "$work/receipt/inputs.txt"
"${prefix}gcc" -v > "$work/receipt/compiler.txt" 2>&1
"${prefix}ld" --version > "$work/receipt/binutils.txt"
gcc --version > "$work/receipt/hostcc.txt"
sha256sum "$(readlink -f "${prefix}gcc")" "$(readlink -f "${prefix}ld")" > "$work/receipt/compiler.sha256"
patches=(0001-exynos7880-kvm.patch 0002-arm64-kvm-skip-smc-after-trap.patch 0003-a5-sip-readonly-exit.patch)
blobs=(225b3b44bf2c4d4100d48efa2b962d65adc614d0 7de05f813bd0b6aed66801dcbfe4bed2ecfe3408 82b4849be12394b3d9adf9bfbc3980823ed0f951)
for i in "${!patches[@]}"; do
    p="$work/patches/kernel/patches/${patches[$i]}"
    [[ "$(git -C "$work/patches" hash-object "$p")" == "${blobs[$i]}" ]]
    sha256sum "$p" | tee -a "$work/receipt/patches.sha256"
    git -C "$work/kernel-src" apply --check "$p"
    git -C "$work/kernel-src" apply "$p"
done
config="$work/patches/kernel/configs/SM-A520W.accepted.config"
printf '%s  %s\n' 8d11a581d677f4af05df516395a09dca901e27a660add37ed3a8e4a408243f9a "$config" | sha256sum -c -
cp "$config" "$work/kernel-src/.config"
git -C "$work/kernel-src" diff --binary > "$work/receipt/applied.diff"
git -C "$work/kernel-src" status --short > "$work/receipt/patched-status.txt"
# Use the documented recipe, not a modern replacement compiler or flags.
# A different timestamp/user/host may change the output hash.
env -i HOME="$HOME" PATH="$bin:/usr/bin:/bin" LC_ALL=C \
    make -C "$work/kernel-src" ARCH=arm64 CROSS_COMPILE="$prefix" HOSTCC=gcc CCACHE= \
    -j"$jobs" KCFLAGS="-Os" Image
cp "$work/kernel-src/.config" "$work/receipt/final.config"
sha256sum "$work/receipt/final.config" > "$work/receipt/final-config.sha256"
cmp "$config" "$work/receipt/final.config" || {
    echo "CONFIG_DRIFT: preserve and review before accepting Image" >&2; exit 2;
}
image="$work/kernel-src/arch/arm64/boot/Image"
[[ -s "$image" ]]
python3 - "$image" <<'PY'
from pathlib import Path
import sys
with Path(sys.argv[1]).open("rb") as f:
    f.seek(56)
    if f.read(4) != b"ARM\x64":
        raise SystemExit("Not an ARM64 Linux Image")
PY
cp "$image" "$work/output/Image"
file "$work/output/Image" | tee "$work/receipt/image-type.txt"
sha256sum "$work/output/Image" | tee "$work/receipt/Image.sha256"
wc -c "$work/output/Image" | tee "$work/receipt/Image.size"
printf '%s\n' 'REFERENCE_PHYSICAL_IMAGE_SHA256=1fd0bcc493c9159855ad33a929b666b939077c84abc8e994c99b9d60dbce1a79' \
    'BUILD_ONLY=1' 'FLASHED=0' 'GUEST_RUN=0' >> "$work/receipt/inputs.txt"
echo "KERNEL_SOURCE_BUILD_COMPLETE: $work/output/Image"
