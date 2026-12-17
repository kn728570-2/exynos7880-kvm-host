# Recovery-first installation evidence — SM-A520W

The earlier development route used Download Mode for repeated custom RECOVERY writes; an automatic supervisor reacted to USB enumeration and issued writes. That route was disarmed. The successful route left TWRP in RECOVERY and installed the experimental native kernel in BOOT using a BOOT-only recovery package.

Historical TWRP image: official a5y17lte 3.7.0_9-0, SHA-256 d31e7f918be2eec9422044c65544b02696a836872fb663e778ff2aa28dd9439c. A one-shot RECOVERY installation recorded Heimdall return 0 at 07:39:11 local. This alone was not proof of boot. Subsequent TWRP ADB shell and installation were observed.

## Accepted BOOT-only installation

| Artifact | SHA-256 |
|---|---|
| Kernel Image | fb54322480332ebd1cca8a6e15a024d39857568da6e7e0ceb3fd9b533d3f4ead |
| External initramfs | 70ef8d351f9cd3dfa3dd044d1a568fcf13f97d88858c7d0004c9be6bd121da8b |
| Canadian stock DT payload | 6901ad58956cdb46d1a53c0edf8ecda126f73f045a785d4da577e06be2b5014e |
| Complete boot.img | 3d0727d0d2d2c8ab93810d90deec8fb5b256e42c180a443d3315849f1a131e81 |
| Recovery ZIP | 446ec3ed1e5f0e0b1760180c3b5cc4961dcfac0afb199781e40a6654e784f258 |

The ZIP contained boot.img, META-INF/com/google/android/update-binary and META-INF/com/google/android/updater-script. The script wrote BOOT only, using the verified by-name path /dev/block/platform/13540000.dwmmc0/by-name/BOOT. The ZIP and proprietary input payloads are not distributed.

Sanitized original install receipt:

    START 2026-11-23T15:26:19-07:00
    BOOT partition only; RECOVERY and system preserved.
    BOOT write reported successful.
    INSTALL_RC=0
    END 2026-11-23T15:26:20-07:00

Read-only comparison on 2026-11-23: candidate length 17,391,648 bytes; BOOT readback length 33,554,432 bytes; entire candidate equals readback prefix (true). The candidate and readback were not modified. This is a write-verification result, not by itself a native boot or KVM test.

Subsequent native boot log showed the external SD slot mmcblk1p1, size 15,715,008,512 bytes, removable=0, root marker verification, switch_root, and BOOTLOG_COPY_OK. The marker's private application-specific value is omitted. The first successful generic KVM run followed at 16:12:45 local; see the later [physical acceptance evidence](README.md) for eight independent lanes. Userland tests were then staged on SD through recovery without another BOOT write.

No timing comparison with another platform is asserted. The measured installation interval and subsequent acceptance establish the practical recovery-first path on this unit.
