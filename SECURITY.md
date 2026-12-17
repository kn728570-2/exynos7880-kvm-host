# Security and supported use

Research kernel for an owner-controlled dedicated device, not a security update or daily-driver kernel. Samsung TIMA/RKP and KVM cannot coexist in this implementation; the accepted configuration disables TIMA and Samsung CPU hotplug. EL2 handover depends on firmware behavior. The accepted force mode may continue despite a nonzero monitor return; a refused handover can still fault later. Off mode skips the attempt. Do not assume safe handover on other firmware or models.

Linux 3.18 is obsolete. Isolate experimental hosts from untrusted networks. Preserve verified device-specific recovery. This repository does not distribute a flashable image. Only single-vCPU SM-A520W execution is accepted; SMP and general-purpose Linux guests require further testing.
