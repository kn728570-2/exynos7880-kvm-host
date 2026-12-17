# Canonical A5 kernel and CI compilation

Consolidation in the private development repository carried the complete accepted history to main,
including owner-tested 2db8eae6122d241314054f1f47f15c8129035396
and build handoff fc49b252ff70ee425c3d1e0914fea5e843ef240e.
The donor remains 93a78c2ff693ca58df00c1b50b07f1ea9eb06840.
The historical physical reference Image SHA-256 is
1fd0bcc493c9159855ad33a929b666b939077c84abc8e994c99b9d60dbce1a79
(R5-007; the flash record is kept in the private research repository).
Earlier accepted images and documentation remain historical evidence, not the full-contract reference.
The exact old Jarvis builder remains unchanged.

CI uses an x86-64 runner and Bootlin aarch64 glibc stable 2018.02-2,
GCC 6.4.0, archive checksum pinned in tools/a5-ci/toolchain.env.
Publisher: https://toolchains.bootlin.com/downloads/releases/toolchains/aarch64/tarballs/aarch64--glibc--stable-2018.02-2.sha256.
This is a separately identified archive; its equivalence to the Jarvis installation
is unverified. Compiler binaries and host compiler are recorded.
K0 preserves config bytes, not necessarily Image bytes (build metadata differs).

| Profile | Changes |
|---|---|
| K0 | Exact accepted config; no intended change |
| A1 | RCU offload support, retain idle dynticks; boot-selected CPUs |
| A2 | Full dynticks with RCU and derived accounting; boot-selected CPUs |

All use the same exact three patches in the same order, unchanged baseline
config, -Os and 100 Hz. No new timer repair, CPU isolation, compiler
optimization or memory changes. A1/A2 resolve Kconfig and refuse all
undeclared semantic changes; final config must match resolved bytes.
No boot parameters or CPU allocation are assigned by CI.

Pushes affecting kernel inputs or CI qualify, and an explicit workflow
dispatch can select a profile. Build jobs run independently. Exact
per-profile input keys cover donor/patch pins and build recipe, config,
profile, archive, runner and host dependency identities. Documentation-only
pushes do not trigger this workflow. Previously validated artifacts on
trusted main or this integration CI branch are reused by exact key; missing
artifacts compile; damaged receipts or API failures fail closed. Artifact
retention is 30 days; expiration can require rebuilding. No partial cache
match. A workflow-only change does not itself change the build input key.

Each successful artifact includes raw Image, exact config, change report,
compiler, patch and input identities, checksums and terminal status.
No build result authorizes physical acceptance, flashing, boot packaging,
QEMU changes or baseline promotion. Upstream RFC #4 is independent.
