#!/usr/bin/env python3
"""Kernel-only repack of the accepted SM-A520W BOOT image (RECOVERY_FIRST.md §6.1).

Build-only. Never touches a device: it reads files and writes a new output
directory. It never runs adb, heimdall or twrp.

    repack_boot.py inspect TEMPLATE
    repack_boot.py repack --template T --image IMAGE --out NEW_DIR [--source-zip ZIP]

The image layout is the Samsung variant of the Android v0 boot image.
- A 2048-byte header page: magic `ANDROID!`, sizes and addresses, then
  dt_size at offset 40.
- Kernel, ramdisk, second stage and DT, each padded to the page size.
- A trailer after the last page (`SEANDROIDENFORCE`...).

The header id is SHA-1 over kernel, ramdisk, second and DT, each followed by
its little-endian 32-bit length. The id holds those 20 bytes padded with
zeros.

Safety contract:
- The template's own header digest must verify first. That checks this
  digest algorithm against real bytes before anything is produced.
- By default, template components and addresses must match the accepted
  R5-007 pins in accepted_pins.json; --allow-other-template is needed for any
  other unit.
- Only the kernel bytes, kernel_size and the id change. Every other header
  byte, the ramdisk, second, DT and trailer are preserved exactly; this is
  checked on the output.
- The candidate must be an ARM64 Linux Image, and the result must fit the
  BOOT partition.
- The optional ZIP reuses META-INF from a trusted BOOT-only installer.
  Its updater-script must contain exactly one partition write: boot.img to
  a by-name/BOOT path, and only allowlisted functions. The ZIP is written
  deterministically, tested, and its boot.img is compared with the image.
"""
import argparse
import hashlib
import io
import json
import re
import struct
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PINS = json.loads((HERE / "accepted_pins.json").read_text())
HDR = struct.Struct("<8s10I16s512s32s1024s")
FIELDS = ("magic", "kernel_size", "kernel_addr", "ramdisk_size", "ramdisk_addr",
          "second_size", "second_addr", "tags_addr", "page_size", "dt_size",
          "os_version", "name", "cmdline", "id", "extra_cmdline")
ALLOWED_EDIFY = {"ui_print", "show_progress", "set_progress", "package_extract_file",
                 "assert", "getprop", "is_mounted", "ifelse", "abort", "sleep"}
ZIP_TIME = (1980, 1, 1, 0, 0, 0)


class RepackError(Exception):
    pass


def need(ok, msg):
    if not ok:
        raise RepackError(msg)


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def pad(n, page):
    return (n + page - 1) // page * page


def header_digest(kernel, ramdisk, second, dt):
    h = hashlib.sha1()
    for part in (kernel, ramdisk, second, dt):
        h.update(part)
        h.update(struct.pack("<I", len(part)))
    return h.digest()


def parse(raw):
    need(len(raw) >= HDR.size and raw[:8] == b"ANDROID!", "not an Android boot image")
    h = dict(zip(FIELDS, HDR.unpack_from(raw, 0)))
    page = h["page_size"]
    need(page in (2048, 4096) and len(raw) >= page, "unsupported page size %d" % page)
    off = page
    parts = {}
    for name in ("kernel", "ramdisk", "second", "dt"):
        size = h[name + "_size"]
        need(off + size <= len(raw), "truncated %s" % name)
        parts[name] = raw[off:off + size]
        need(not any(raw[off + size:off + pad(size, page)]), "nonzero padding after %s" % name)
        off += pad(size, page)
    trailer = raw[off:]
    need(trailer.startswith(b"SEANDROIDENFORCE"), "missing SEANDROIDENFORCE trailer")
    digest = header_digest(parts["kernel"], parts["ramdisk"], parts["second"], parts["dt"])
    return {"header": h, "parts": parts, "trailer": trailer, "content_end": off,
            "digest_ok": h["id"] == digest + b"\0" * 12, "digest": digest}


def describe(img):
    h = img["header"]
    return {
        "page_size": h["page_size"],
        "addresses": {k: hex(h[k]) for k in ("kernel_addr", "ramdisk_addr", "second_addr", "tags_addr")},
        "sizes": {k: h[k + "_size"] for k in ("kernel", "ramdisk", "second", "dt")},
        "cmdline_empty": not h["cmdline"].strip(b"\0") and not h["extra_cmdline"].strip(b"\0"),
        "header_sha1": img["digest"].hex(),
        "header_digest_ok": img["digest_ok"],
        "components_sha256": {k: sha256(v) for k, v in img["parts"].items()},
        "trailer_hex": img["trailer"].hex(),
    }


def check_pins(img, raw):
    d = describe(img)
    c = PINS["components"]
    h = PINS["header"]
    need(d["page_size"] == h["page_size"], "page size differs from accepted")
    for k in ("kernel_addr", "ramdisk_addr", "second_addr", "tags_addr"):
        need(img["header"][k] == h[k], "%s differs from accepted" % k)
    need(d["cmdline_empty"], "command line is not empty")
    need(d["components_sha256"]["ramdisk"] == c["ramdisk_sha256"], "ramdisk differs from accepted")
    need(d["components_sha256"]["dt"] == c["dt_sha256"], "DT differs from accepted")
    need(d["components_sha256"]["second"] == c["second_sha256"], "second stage differs from accepted")
    need(d["trailer_hex"] == c["trailer_hex"], "trailer differs from accepted")


def build(template_raw, kernel):
    img = parse(template_raw)
    page = img["header"]["page_size"]
    p = img["parts"]
    digest = header_digest(kernel, p["ramdisk"], p["second"], p["dt"])
    hdr = bytearray(template_raw[:page])
    struct.pack_into("<I", hdr, 8, len(kernel))
    hdr[576:608] = digest + b"\0" * 12
    out = bytearray(hdr)
    for part in (kernel, p["ramdisk"], p["second"], p["dt"]):
        out += part + b"\0" * (pad(len(part), page) - len(part))
    out += img["trailer"]
    return bytes(out)


def verify_kernel_only(template_raw, out_raw, kernel):
    a, b = parse(template_raw), parse(out_raw)
    need(b["digest_ok"], "output header digest does not verify")
    need(b["parts"]["kernel"] == kernel, "output kernel differs from candidate")
    for k in ("ramdisk", "second", "dt"):
        need(a["parts"][k] == b["parts"][k], "%s changed" % k)
    need(a["trailer"] == b["trailer"], "trailer changed")
    page = a["header"]["page_size"]
    ha, hb = bytearray(template_raw[:page]), bytearray(out_raw[:page])
    for buf in (ha, hb):
        buf[8:12] = b"\0" * 4
        buf[576:608] = b"\0" * 32
    need(ha == hb, "header bytes other than kernel_size/id changed")


def check_updater_script(text):
    calls = re.findall(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*\(", text)
    bad = sorted(set(calls) - ALLOWED_EDIFY)
    need(not bad, "updater-script uses non-allowlisted functions: " + ", ".join(bad))
    writes = re.findall(r'package_extract_file\s*\(\s*"([^"]*)"\s*,\s*"([^"]*)"\s*\)', text)
    need(len(writes) == calls.count("package_extract_file") == 1,
         "updater-script must contain exactly one package_extract_file")
    src, dst = writes[0]
    need(src == "boot.img" and dst.endswith("/by-name/BOOT"),
         "the only write must be boot.img to a by-name/BOOT path, found %s -> %s" % (src, dst))
    return dst


def build_zip(source_zip_raw, boot_raw, expect_binary_sha):
    src = zipfile.ZipFile(io.BytesIO(source_zip_raw))
    need(src.testzip() is None, "source ZIP failed integrity test")
    names = set(src.namelist())
    need(names == {"boot.img", "META-INF/com/google/android/update-binary",
                   "META-INF/com/google/android/updater-script"},
         "source ZIP must contain exactly boot.img and the two META-INF installer files")
    binary = src.read("META-INF/com/google/android/update-binary")
    need(sha256(binary) == expect_binary_sha, "update-binary is not the trusted binary")
    target = check_updater_script(src.read("META-INF/com/google/android/updater-script").decode())
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name in ("META-INF/com/google/android/update-binary",
                     "META-INF/com/google/android/updater-script", "boot.img"):
            old = src.getinfo(name)
            info = zipfile.ZipInfo(name, ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = old.external_attr
            info.create_system = 3
            z.writestr(info, boot_raw if name == "boot.img" else src.read(name))
    raw = buf.getvalue()
    check = zipfile.ZipFile(io.BytesIO(raw))
    need(check.testzip() is None, "output ZIP failed integrity test")
    need(check.read("boot.img") == boot_raw, "ZIP boot.img differs from prepared image")
    return raw, target


def repack(template_path, image_path, out_dir, source_zip=None, allow_other=False,
           partition_size=None):
    template_raw = Path(template_path).read_bytes()
    kernel = Path(image_path).read_bytes()
    img = parse(template_raw)
    need(img["digest_ok"], "template header digest does not verify; refusing")
    if not allow_other:
        check_pins(img, template_raw)
    need(len(kernel) > 64 and kernel[56:60] == b"ARM\x64", "candidate is not an ARM64 Linux Image")
    out_raw = build(template_raw, kernel)
    verify_kernel_only(template_raw, out_raw, kernel)
    limit = partition_size or PINS["boot_partition_size"]
    need(len(out_raw) <= limit, "output %d bytes exceeds BOOT partition %d" % (len(out_raw), limit))
    out = Path(out_dir)
    need(not out.exists(), "output directory must not exist")
    receipt = {
        "schema": "a5.boot-repack/1",
        "template": {"path": str(template_path), "size": len(template_raw), "sha256": sha256(template_raw),
                     "matches_accepted_template": sha256(template_raw) == PINS["template"]["sha256"]},
        "image": {"path": str(image_path), "size": len(kernel), "sha256": sha256(kernel)},
        "boot": dict(describe(parse(out_raw)), size=len(out_raw), sha256=sha256(out_raw)),
        "layout_changed": len(kernel) != img["header"]["kernel_size"],
        "reproduces_r5_007": sha256(out_raw) == PINS["reference"]["boot_sha256"],
        "flashed": False,
    }
    zip_raw = None
    if source_zip:
        zraw = Path(source_zip).read_bytes()
        zip_raw, target = build_zip(zraw, out_raw, PINS["updater_binary_sha256"])
        receipt["zip"] = {"source_sha256": sha256(zraw),
                          "source_is_trusted": sha256(zraw) == PINS["trusted_source_zip_sha256"],
                          "size": len(zip_raw), "sha256": sha256(zip_raw), "write_target": target}
    out.mkdir(parents=True)
    (out / "boot.img").write_bytes(out_raw)
    if zip_raw is not None:
        (out / "kvm-boot.zip").write_bytes(zip_raw)
    (out / "REPACK_RECEIPT.json").write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    return receipt


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("inspect")
    i.add_argument("image")
    r = sub.add_parser("repack")
    r.add_argument("--template", required=True)
    r.add_argument("--image", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--source-zip")
    r.add_argument("--allow-other-template", action="store_true")
    r.add_argument("--partition-size", type=int)
    a = p.parse_args(argv)
    try:
        if a.cmd == "inspect":
            print(json.dumps(describe(parse(Path(a.image).read_bytes())), indent=2, sort_keys=True))
        else:
            rec = repack(a.template, a.image, a.out, a.source_zip, a.allow_other_template, a.partition_size)
            print("BOOT_REPACK_GREEN boot_sha256=%s size=%d header_sha1=%s reproduces_r5_007=%s" % (
                rec["boot"]["sha256"], rec["boot"]["size"], rec["boot"]["header_sha1"], rec["reproduces_r5_007"]))
    except (RepackError, OSError, zipfile.BadZipFile) as e:
        print("BOOT_REPACK_REFUSED: %s" % e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
