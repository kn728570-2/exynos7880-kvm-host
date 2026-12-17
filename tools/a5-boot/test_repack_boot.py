#!/usr/bin/env python3
"""Tests for repack_boot.py.

The synthetic tests always run. The R5-007 replay runs when the original files
are available locally (they are not in Git):

    A5_BOOT_TEMPLATE=/path/boot-a5-v0.6-correct-header-20261124.img \
    A5_BOOT_REFERENCE_IMAGE=/path/Image  (SHA-256 1fd0bcc4...) \
    [A5_BOOT_SOURCE_ZIP=/path/A5-STAGE2-BOOT-only.zip] \
    python3 tools/a5-boot/test_repack_boot.py

It must reproduce the flashed R5-007 boot.img (93f23e55...) and header SHA-1
(08e4d57c...) exactly.
"""
import copy
import hashlib
import io
import json
import os
import struct
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import repack_boot as rb  # noqa: E402

PAGE = 2048
TRAILER = bytes.fromhex(rb.PINS["components"]["trailer_hex"])


def arm64_image(size, seed):
    b = bytearray(hashlib.sha256(seed).digest() * (size // 32 + 1))[:size]
    b[56:60] = b"ARM\x64"
    return bytes(b)


def make_boot(kernel, ramdisk, dt, second=b"", digest_ok=True, trailer=TRAILER):
    h = rb.PINS["header"]
    digest = rb.header_digest(kernel, ramdisk, second, dt)
    if not digest_ok:
        digest = b"\x55" * 20
    hdr = rb.HDR.pack(b"ANDROID!", len(kernel), h["kernel_addr"], len(ramdisk), h["ramdisk_addr"],
                      len(second), h["second_addr"], h["tags_addr"], PAGE, len(dt), 0,
                      b"", b"", digest + b"\0" * 12, b"")
    out = bytearray(hdr + b"\0" * (PAGE - len(hdr)))
    for part in (kernel, ramdisk, second, dt):
        out += part + b"\0" * (rb.pad(len(part), PAGE) - len(part))
    return bytes(out) + trailer


def installer_zip(script, binary=b"#!/sbin/sh\ntrusted\n", boot=b"old"):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("META-INF/com/google/android/update-binary", binary)
        z.writestr("META-INF/com/google/android/updater-script", script)
        z.writestr("boot.img", boot)
    return buf.getvalue()


GOOD_SCRIPT = ('ui_print("BOOT only");\n'
               'package_extract_file("boot.img", "/dev/block/platform/13540000.dwmmc0/by-name/BOOT");\n'
               'ui_print("done");\n')


class Synthetic(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.ramdisk = b"R" * 5000
        self.dt = b"D" * 4096
        self.old_kernel = arm64_image(9001, b"old")
        self.template = make_boot(self.old_kernel, self.ramdisk, self.dt)
        self.binary = b"#!/sbin/sh\ntrusted\n"
        self.saved = copy.deepcopy(rb.PINS)
        c = rb.PINS["components"]
        c["ramdisk_sha256"] = rb.sha256(self.ramdisk)
        c["dt_sha256"] = rb.sha256(self.dt)
        rb.PINS["updater_binary_sha256"] = rb.sha256(self.binary)
        (self.tmp / "template.img").write_bytes(self.template)

    def tearDown(self):
        rb.PINS.clear()
        rb.PINS.update(self.saved)

    def put(self, name, data):
        p = self.tmp / name
        p.write_bytes(data)
        return p

    def run_repack(self, kernel, out="out", **kw):
        return rb.repack(self.tmp / "template.img", self.put("Image", kernel), self.tmp / out, **kw)

    def test_template_digest_algorithm_round_trip(self):
        img = rb.parse(self.template)
        self.assertTrue(img["digest_ok"])
        self.assertEqual(img["trailer"], TRAILER)

    def test_same_size_kernel_changes_only_kernel_size_and_id(self):
        new = arm64_image(9001, b"new")
        rec = self.run_repack(new)
        out = (self.tmp / "out/boot.img").read_bytes()
        self.assertEqual(len(out), len(self.template))
        diff = [i for i in range(len(out)) if out[i] != self.template[i]]
        k0 = PAGE
        self.assertTrue(all(576 <= i < 608 or k0 <= i < k0 + 9001 for i in diff))
        self.assertFalse(rec["layout_changed"])
        self.assertTrue(rec["boot"]["header_digest_ok"])
        self.assertFalse(rec["flashed"])

    def test_output_is_deterministic(self):
        new = arm64_image(9001, b"new")
        a = self.run_repack(new, "o1")["boot"]["sha256"]
        b = self.run_repack(new, "o2")["boot"]["sha256"]
        self.assertEqual(a, b)

    def test_different_size_kernel_recomputes_layout(self):
        new = arm64_image(12345, b"bigger")
        rec = self.run_repack(new)
        self.assertTrue(rec["layout_changed"])
        out = rb.parse((self.tmp / "out/boot.img").read_bytes())
        self.assertEqual(out["parts"]["kernel"], new)
        self.assertEqual(out["parts"]["ramdisk"], self.ramdisk)
        self.assertEqual(out["parts"]["dt"], self.dt)
        self.assertTrue(out["digest_ok"])

    def test_refuses_template_with_bad_digest(self):
        self.put("template.img", make_boot(self.old_kernel, self.ramdisk, self.dt, digest_ok=False))
        with self.assertRaisesRegex(rb.RepackError, "template header digest"):
            self.run_repack(arm64_image(9001, b"new"))

    def test_refuses_template_without_trailer(self):
        self.put("template.img", make_boot(self.old_kernel, self.ramdisk, self.dt, trailer=b""))
        with self.assertRaisesRegex(rb.RepackError, "SEANDROIDENFORCE"):
            self.run_repack(arm64_image(9001, b"new"))

    def test_refuses_non_accepted_components_unless_allowed(self):
        self.put("template.img", make_boot(self.old_kernel, b"X" * 5000, self.dt))
        with self.assertRaisesRegex(rb.RepackError, "ramdisk differs"):
            self.run_repack(arm64_image(9001, b"new"))
        rec = self.run_repack(arm64_image(9001, b"new"), allow_other=True)
        self.assertTrue(rec["boot"]["header_digest_ok"])

    def test_refuses_non_arm64_image(self):
        with self.assertRaisesRegex(rb.RepackError, "ARM64"):
            self.run_repack(b"\0" * 9001)

    def test_refuses_oversize_for_partition(self):
        with self.assertRaisesRegex(rb.RepackError, "exceeds BOOT partition"):
            self.run_repack(arm64_image(9001, b"new"), partition_size=PAGE * 4)

    def test_refuses_existing_output_dir(self):
        (self.tmp / "out").mkdir()
        with self.assertRaisesRegex(rb.RepackError, "must not exist"):
            self.run_repack(arm64_image(9001, b"new"))

    def test_zip_reuses_installer_and_embeds_new_boot(self):
        z = self.put("src.zip", installer_zip(GOOD_SCRIPT, self.binary))
        rec = self.run_repack(arm64_image(9001, b"new"), source_zip=z)
        out = zipfile.ZipFile(self.tmp / "out/kvm-boot.zip")
        self.assertIsNone(out.testzip())
        self.assertEqual(out.read("boot.img"), (self.tmp / "out/boot.img").read_bytes())
        self.assertEqual(out.read("META-INF/com/google/android/update-binary"), self.binary)
        self.assertTrue(rec["zip"]["write_target"].endswith("/by-name/BOOT"))
        again = self.run_repack(arm64_image(9001, b"new"), out="o2", source_zip=z)
        self.assertEqual(rec["zip"]["sha256"], again["zip"]["sha256"])

    def test_zip_refuses_untrusted_binary(self):
        z = self.put("src.zip", installer_zip(GOOD_SCRIPT, b"other"))
        with self.assertRaisesRegex(rb.RepackError, "trusted binary"):
            self.run_repack(arm64_image(9001, b"new"), source_zip=z)

    def test_zip_refuses_extra_writes_or_functions(self):
        for script in (
            GOOD_SCRIPT + 'package_extract_file("boot.img", "/dev/block/by-name/RECOVERY");\n',
            GOOD_SCRIPT + 'format("ext4", "EMMC", "/dev/block/by-name/USERDATA", "0", "/data");\n',
            GOOD_SCRIPT + 'run_program("/sbin/sh", "-c", "x");\n',
            'package_extract_file("boot.img", "/dev/block/by-name/RECOVERY");\n',
        ):
            with self.subTest(script=script.splitlines()[-1]):
                z = self.put("src.zip", installer_zip(script, self.binary))
                with self.assertRaises(rb.RepackError):
                    self.run_repack(arm64_image(9001, b"new"), out="o-" + hashlib.sha1(script.encode()).hexdigest()[:8],
                                    source_zip=z)

    def test_cli_refusal_exit_code(self):
        rc = rb.main(["repack", "--template", str(self.tmp / "template.img"),
                      "--image", str(self.put("bad", b"\0" * 100)), "--out", str(self.tmp / "cli")])
        self.assertEqual(rc, 2)
        self.assertFalse((self.tmp / "cli").exists())


@unittest.skipUnless(os.environ.get("A5_BOOT_TEMPLATE") and os.environ.get("A5_BOOT_REFERENCE_IMAGE"),
                     "R5-007 originals not available (set A5_BOOT_TEMPLATE and A5_BOOT_REFERENCE_IMAGE)")
class R5007Replay(unittest.TestCase):
    def test_reproduces_flashed_r5_007(self):
        ref = rb.PINS["reference"]
        template = Path(os.environ["A5_BOOT_TEMPLATE"])
        image = Path(os.environ["A5_BOOT_REFERENCE_IMAGE"])
        self.assertEqual(rb.sha256(template.read_bytes()), rb.PINS["template"]["sha256"])
        self.assertEqual(rb.sha256(image.read_bytes()), ref["image_sha256"])
        out = Path(tempfile.mkdtemp()) / "r5007"
        rec = rb.repack(template, image, out, os.environ.get("A5_BOOT_SOURCE_ZIP"))
        self.assertEqual(rec["boot"]["sha256"], ref["boot_sha256"])
        self.assertEqual(rec["boot"]["size"], ref["boot_size"])
        self.assertEqual(rec["boot"]["header_sha1"], ref["header_sha1"])
        self.assertTrue(rec["reproduces_r5_007"])
        if "zip" in rec:
            self.assertTrue(rec["zip"]["source_is_trusted"])


if __name__ == "__main__":
    unittest.main()
