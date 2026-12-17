#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
profile=${1:?profile}
case "$profile" in K0|A1|A2|T1|A1ON|A2ON) ;; *) exit 2;; esac
# K0/A1/A2 inputs are unchanged. T1 hashes its derived script and variant patch.
build=tools/a5-ci/build.sh; extra=()
if [[ "$profile" == T1 ]]; then build=tools/a5-ci/build_variant.sh; extra=(kernel/variants/T1/*.patch); fi
if [[ "$profile" == A1ON || "$profile" == A2ON ]]; then build=tools/a5-ci/build_cmdline.sh; fi
# Exact effective inputs, not repository revision or documentation. Host runner
# identity is included to avoid reusing output produced in a different environment.
{
  printf '%s\n' 'a5-kernel-input-v1' "${ImageOS:-unknown}" "${ImageVersion:-unknown}"
  sha256sum kernel/configs/SM-A520W.accepted.config kernel/patches/*.patch \
    "kernel/profiles/$profile.json" "$build" tools/a5-ci/profile.py tools/a5-ci/toolchain.env ${extra[@]+"${extra[@]}"}
  gcc --version
  dpkg-query -W gcc make binutils libc6-dev bc bison flex libssl-dev libelf-dev libncurses-dev python3
} | sha256sum | cut -d ' ' -f 1
