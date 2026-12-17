# Preserve the existing trusted origins and admit only the completed, exact
# owner-requested A1ON/A2ON build on the historical cmdline branch.
.path == ".github/workflows/a5-kernel.yml" and .status == "completed"
and .event != "pull_request_target"
and (
  .head_branch == "main"
  or .head_branch == "ci/a5-kernel-profiles-20261209"
  or (
    ($profile == "A1ON" or $profile == "A2ON")
    and .id == 48476273164
    and .head_branch == "ci/a5-kernel-cmdline-20261210"
    and .head_sha == "7bf457fa367f17f1d2f627e7dc6e0aa7665a585d"
    and .event == "push"
    and .conclusion == "success"
  )
)
