#!/usr/bin/env python3
"""Resolve only declared Kconfig changes; never relax the accepted K0 guard."""
import argparse
import json
import re
from pathlib import Path

LINE = re.compile(r"^(?:CONFIG_([A-Za-z0-9_]+)=(.*)|# CONFIG_([A-Za-z0-9_]+) is not set)$")
PINNED = {
    "KVM": "y", "KVM_ARM_HOST": "y", "KVM_ARM_VGIC": "y",
    "KVM_ARM_TIMER": "y", "KVM_ARM_MAX_VCPUS": "4",
    "SMP": "y", "NR_CPUS": "8", "HZ": "100", "PREEMPT": "y",
    "ARM64_4K_PAGES": "y", "ARM64_VA_BITS": "39",
    "CC_OPTIMIZE_FOR_SIZE": "y",
}

def parse(text):
    result = {}
    for line in text.splitlines():
        m = LINE.fullmatch(line)
        if not m:
            continue
        key, value = (m[1], m[2]) if m[1] else (m[3], "n")
        if key in result:
            raise ValueError("duplicate config symbol: " + key)
        result[key] = value
    return result

def prepare(original, requested):
    parse(original)
    remaining = dict(requested)
    lines = []
    for line in original.splitlines():
        m = LINE.fullmatch(line)
        key = (m[1] or m[3]) if m else None
        if key in remaining:
            value = remaining.pop(key)
            line = f"CONFIG_{key}={value}" if value != "n" else f"# CONFIG_{key} is not set"
        lines.append(line)
    for key, value in remaining.items():
        lines.append(f"CONFIG_{key}={value}" if value != "n" else f"# CONFIG_{key} is not set")
    return "\n".join(lines) + "\n"

def validate(original, final, profile):
    a, b = parse(original), parse(final)
    required = dict(profile["resolved"])
    for key, value in PINNED.items():
        if a.get(key) != value or b.get(key) != value:
            raise ValueError(f"protected config drift {key}")
    for key, value in required.items():
        if b.get(key, "n") != value:
            raise ValueError(f"requested config not resolved {key}: {b.get(key)} != {value}")
    diff = {k: [a.get(k, "n"), b.get(k, "n")] for k in sorted(a.keys() | b.keys())
            if a.get(k, "n") != b.get(k, "n")}
    unexpected = set(diff) - set(required)
    if unexpected:
        raise ValueError("undeclared config drift: " + json.dumps({k: diff[k] for k in sorted(unexpected)}))
    if profile["name"] == "K0" and original != final:
        raise ValueError("K0 byte config drift")
    return diff

def main():
    p = argparse.ArgumentParser()
    p.add_argument("operation", choices=["prepare", "validate"])
    p.add_argument("profile", type=Path)
    p.add_argument("original", type=Path)
    p.add_argument("candidate", type=Path)
    a = p.parse_args()
    profile = json.loads(a.profile.read_text())
    original = a.original.read_text()
    if a.operation == "prepare":
        a.candidate.write_text(original if profile["name"] == "K0" else prepare(original, profile["requested"]))
    else:
        print(json.dumps(validate(original, a.candidate.read_text(), profile), indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
