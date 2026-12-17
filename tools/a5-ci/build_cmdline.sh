#!/usr/bin/env bash
# Build-only candidate recipe. No phone, boot package, QEMU or flash operations.
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/../.." && pwd)
cd "$root"
profile=${1:?A1ON or A2ON}
out=${2:?new absolute artifact directory}
key=${3:?source key}
case "$profile" in A1ON|A2ON) ;; *) exit 2;; esac
[[ "$out" == /* && ! -e "$out" && ! -L "$out" ]]
[[ "$key" =~ ^[0-9a-f]{64}$ && "$(uname -m)" == x86_64 ]]
mkdir -p "$out"
exec > >(tee "$out/build.log") 2>&1
trap 'rc=$?; printf "KERNEL_BUILD_RC=%s\n" "$rc" > "$out/terminal.txt"; exit "$rc"' EXIT
source tools/a5-ci/toolchain.env
upstream=93a78c2ff693ca58df00c1b50b07f1ea9eb06840
accepted=kernel/configs/SM-A520W.accepted.config
spec="kernel/profiles/$profile.json"
patches=(0001-exynos7880-kvm.patch 0002-arm64-kvm-skip-smc-after-trap.patch 0003-a5-sip-readonly-exit.patch)
blobs=(225b3b44bf2c4d4100d48efa2b962d65adc614d0 7de05f813bd0b6aed66801dcbfe4bed2ecfe3408 82b4849be12394b3d9adf9bfbc3980823ed0f951)
sha256sum -c SHA256SUMS.txt
printf '%s  %s\n' 8d11a581d677f4af05df516395a09dca901e27a660add37ed3a8e4a408243f9a "$accepted" | sha256sum -c -
work=$(mktemp -d "${RUNNER_TEMP:-/tmp}/a5-$profile.XXXXXX")
df -h "$work"
free -h
curl --fail --location --retry 3 --max-time 600 "$TOOLCHAIN_BASE/$TOOLCHAIN_ARCHIVE" -o "$work/$TOOLCHAIN_ARCHIVE"
(cd "$work"; printf '%s  %s\n' "$TOOLCHAIN_SHA256" "$TOOLCHAIN_ARCHIVE" | sha256sum -c -)
mkdir "$work/toolchain"
tar -xjf "$work/$TOOLCHAIN_ARCHIVE" --strip-components=1 -C "$work/toolchain"
prefix="$work/toolchain/bin/aarch64-buildroot-linux-gnu-"
test -x "${prefix}gcc"
test -x "${prefix}ld"
[[ "$("${prefix}gcc" -dumpmachine)" == aarch64-buildroot-linux-gnu ]]
"${prefix}gcc" -v > "$out/compiler.txt" 2>&1
grep -F 'gcc version 6.4.0' "$out/compiler.txt"
grep -F 'Buildroot 2018.02-rc2' "$out/compiler.txt"
"${prefix}ld" --version > "$out/binutils.txt"
gcc --version > "$out/hostcc.txt"
sha256sum "$(readlink -f "${prefix}gcc")" "$(readlink -f "${prefix}ld")" > "$out/compiler.sha256"
git init -q "$work/src"
git -C "$work/src" remote add origin https://github.com/Exynos7880-Linux/android_kernel_samsung_universal7880.git
git -C "$work/src" fetch --depth=1 origin "$upstream"
git -C "$work/src" checkout --detach FETCH_HEAD
[[ "$(git -C "$work/src" rev-parse HEAD)" == "$upstream" ]]
for i in "${!patches[@]}"; do
  p="$root/kernel/patches/${patches[$i]}"
  [[ "$(git hash-object "$p")" == "${blobs[$i]}" ]]
  sha256sum "$p" >> "$out/patches.sha256"
  git -C "$work/src" apply --check "$p"
  git -C "$work/src" apply "$p"
done
git -C "$work/src" diff --binary > "$out/applied.diff"
# Include newly added source files in the receipt as well.
git -C "$work/src" status --short > "$out/patched-status.txt"
python3 tools/a5-ci/profile.py prepare "$spec" "$accepted" "$work/src/.config"
make_args=(ARCH=arm64 CROSS_COMPILE="$prefix" HOSTCC=gcc CCACHE= KCFLAGS=-Os)
run_make() {
  env -i HOME="$HOME" PATH="$work/toolchain/bin:/usr/bin:/bin" LC_ALL=C \
    KBUILD_BUILD_USER=a5-ci KBUILD_BUILD_HOST=github-actions \
    make -C "$work/src" "${make_args[@]}" "$@"
}
if [[ "$profile" != K0 ]]; then
  run_make olddefconfig
  cp "$work/src/.config" "$out/resolved.config"
  python3 tools/a5-ci/profile.py validate "$spec" "$accepted" "$out/resolved.config" > "$out/config-diff.json"
fi
run_make -j"$(nproc)" Image
cp "$work/src/.config" "$out/final.config"
if [[ "$profile" == K0 ]]; then
  cmp "$accepted" "$out/final.config"
else
  cmp "$out/resolved.config" "$out/final.config"
fi
python3 tools/a5-ci/profile.py validate "$spec" "$accepted" "$out/final.config" > "$out/config-diff.json"
cp "$work/src/arch/arm64/boot/Image" "$out/Image"
python3 - "$out/Image" <<'PY'
from pathlib import Path
import sys
p = Path(sys.argv[1])
with p.open("rb") as f:
    f.seek(56)
    if f.read(4) != b"ARM\x64":
        raise SystemExit("not an ARM64 Linux Image")
PY
printf '%s\n' "$key" > "$out/input-key.txt"
printf '%s\n' "$profile" > "$out/profile.txt"
printf '%s\n' "upstream=$upstream" "repository_commit=$(git rev-parse HEAD)" \
    "toolchain_archive=$TOOLCHAIN_ARCHIVE" "toolchain_sha256=$TOOLCHAIN_SHA256" \
    "ARCH=arm64" "HOSTCC=gcc" "KCFLAGS=-Os" "BUILD_ONLY=1" "FLASHED=0" "GUEST_RUN=0" \
    "PHYSICAL_REFERENCE_IMAGE_SHA256=1fd0bcc493c9159855ad33a929b666b939077c84abc8e994c99b9d60dbce1a79" \
    "toolchain_archive_matches_Jarvis=UNVERIFIED" > "$out/inputs.txt"
(cd "$out"; sha256sum Image final.config config-diff.json input-key.txt profile.txt inputs.txt compiler.txt compiler.sha256 binutils.txt hostcc.txt patches.sha256 applied.diff patched-status.txt > artifact.sha256)
echo "KERNEL_SOURCE_BUILD_COMPLETE profile=$profile key=$key"
