#!/usr/bin/env bash
# Search trusted workflow runs only. API errors and damaged receipts are failures,
# not reasons to start redundant compilation.
set -euo pipefail
profile=${1:?profile}
key=${2:?key}
out=${3:?destination}
name="a5-kernel-$profile-$key"
[[ "$key" =~ ^[0-9a-f]{64}$ && ! -e "$out" ]]
ids=$(gh api --paginate "repos/$GITHUB_REPOSITORY/actions/artifacts?name=$name&per_page=100" \
  --jq ".artifacts[] | select(.name == \"$name\" and .expired == false) | .workflow_run.id")
while IFS= read -r id; do
  [[ -n "$id" && "$id" != "$GITHUB_RUN_ID" ]] || continue
  run=$(gh api "repos/$GITHUB_REPOSITORY/actions/runs/$id")
  if ! jq -e --arg profile "$profile" -f tools/a5-ci/reuse-origin.jq <<<"$run" >/dev/null; then
    continue
  fi
  mkdir "$out"
  gh run download "$id" --repo "$GITHUB_REPOSITORY" --name "$name" --dir "$out"
  (cd "$out"; sha256sum -c artifact.sha256)
  [[ "$(cat "$out/input-key.txt")" == "$key" && "$(cat "$out/profile.txt")" == "$profile" ]]
  [[ "$(cat "$out/terminal.txt")" == KERNEL_BUILD_RC=0 ]]
  python3 tools/a5-ci/profile.py validate "kernel/profiles/$profile.json" kernel/configs/SM-A520W.accepted.config "$out/final.config"
  echo "REUSED_FROM_RUN=$id"
  printf 'reused=true\n' >> "$GITHUB_OUTPUT"
  exit 0
done <<<"$ids"
printf 'reused=false\n' >> "$GITHUB_OUTPUT"
