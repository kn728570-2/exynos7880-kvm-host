# Contributing

If you reproduce this on another device, we'd like to know what worked and what didn't. Include the model and firmware revision, source commit, kernel config, compiler, exact commands and logs. Leave out serial numbers, account details and credentials. A build or boot log alone does not establish KVM guest execution; use the supplied guest tests where possible.

Keep patches small enough to review. Separate board-specific host changes, KVM changes, QEMU compatibility and unrelated cleanups. Preserve attribution and the original licenses. The historical kernel tree has guidance in Documentation/CodingStyle, Documentation/SubmittingPatches and Documentation/SubmitChecklist; use those conventions when preparing changes for that tree, and confirm the destination maintainers' current requirements. The pinned Exynos7880-Linux tree is a downstream fork, not the current mainline Linux tree.

For QEMU, read its [submission guide](https://www.qemu.org/docs/master/devel/submitting-a-patch.html), [coding style](https://www.qemu.org/docs/master/devel/style.html) and [code provenance policy](https://www.qemu.org/docs/master/devel/code-provenance.html). QEMU reviews patch series by email, normally against current master. Its current policy declines contributions containing or derived from AI-generated content; research or debugging with AI is permitted if generated output is not included. Our companion 10.0.2 patches are independent compatibility work, not a submission-ready upstream series. Do not submit them as-is or disguise their provenance. Any future upstream work must comply with the destination's policy and actual authorship/sign-off requirements.

The optional SKILL.md is for downstream users working with an AI assistant, not a request to upstream maintainers to use one. It does not override any contribution policy.

Before a public release, confirm the applicable licenses and rights for the reference-derived portions and all test sources. A credit or a repository-level GPL license alone does not establish permission for every third-party contribution.
