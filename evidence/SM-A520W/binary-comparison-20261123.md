# Independent Image comparison — 2026-11-23

## Observations

Compared the actual physically accepted Image with the independently rebuilt Image, without changing either file. Both are 15,406,648 bytes.

| Item | Accepted physical build | Independent build |
|---|---|---|
| Image SHA-256 | fb54322480332ebd1cca8a6e15a024d39857568da6e7e0ceb3fd9b533d3f4ead | 0fe2f614c24fa0797dff8740933ae0fa032146c70fc6a493e32279694521c9f5 |
| GNU build ID | 20fcb7bff70f2b49d0fbc07d45a7f8a24abf1964 | 2521709f377e2ce34d982a9b392cd06f8971cc25 |

Exactly 381 bytes differ. Comparing 64 KiB blocks, then 512-byte blocks, isolated six differing regions. Offsets are relative to the flat Image.

| 512-byte block start | Explained difference |
|---|---|
| 0x684c00 | One instruction byte in sec_debug_post_panic_handler; linux_banner pointer add immediate changes from 0x90 to 0x88 |
| 0x985000 | linux_proc_banner and linux_banner; compiler user, host, build timestamp and string layout |
| 0xd1e400 | GNU build ID |
| 0xd1f600 | One instruction byte in start_kernel; linux_banner pointer add immediate changes from 0x90 to 0x88 |
| 0xd8b200 | Embedded default initramfs compressed bytes and archive size |
| 0xdb5600 | init_uts_ns build timestamp |

The two instructions are respectively 0x91024021 and 0x91022021 in the accepted and independent builds; both are ADD X1,X1, immediate. Their targets are the respective linux_banner addresses. No other machine-code byte differs.

Both default initramfs archives contain dev, dev/console, root and TRAILER!!! with identical modes, ownership, device numbers and contents. Compressed lengths are 134 and 133 bytes; decompressed lengths are both 512 bytes. Normalizing only CPIO entry mtimes yields the same decompressed SHA-256: 0735e8cce5a602ba322a266a62f2c3fa6529bfcab819b3ae888d1cec46966afe.

System.map SHA-256 after excluding the two symbols linux_banner and __irf_end is identical: 48c3f6e256511ef4840ddb297c14b6b232a3fd152269d86bb1dce315b6484787.

Replacing the six differing regions in an in-memory copy of the independent Image with the accepted Image regions yielded the exact accepted Image SHA-256. This is a comparison proof, not a build method or a newly reproduced hardware result.

## Inherited modpost warning

Both original and independent vmlinux.o produced this identical verbose diagnostic:

    WARNING: vmlinux.o(.text+0x377960): Section mismatch in reference from the function ect_parse_binary_header() to the function .init.text:ect_init_map_io()

Neither function is modified by the KVM patch. The Exynos 7880 clock initializer is __init and calls ect_parse_binary_header(), which lacks the annotation and calls ect_init_map_io(), which is __init. An annotation fix is a separate proposed cleanup, not included in the accepted patch.

## Interpretation and limits

All observed Image differences have been classified as build-generated metadata or the two references to the relocated banner. The exact-flag independent build was storage-limited; the successful build suppressed DWARF using -g0 while retaining the original configuration. Raw Images are not byte-identical. The independent Image has not been booted on hardware. A future deterministic recipe should control build user, host, timestamp, default CPIO entry mtimes and build-ID generation; exact reproducibility of that recipe is not yet demonstrated. This evidence does not establish physical execution on another device.
