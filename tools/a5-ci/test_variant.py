#!/usr/bin/env python3
"""Negative controls for the derived T1 build script."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import derive_variant as d  # noqa: E402


class VariantTest(unittest.TestCase):
    def test_committed_script_matches_derivation(self):
        self.assertEqual((HERE / "build_variant.sh").read_text(), d.derive())

    def test_variant_patch_blob_pinned(self):
        blob = subprocess.check_output(
            ["git", "hash-object", str(d.ROOT / "kernel/variants/T1" / Path(d.PATCH).name)],
            text=True).strip()
        self.assertEqual(blob, d.PATCH_BLOB)

    def test_only_t1_accepted_and_k0_config_contract(self):
        s = d.derive()
        self.assertIn('case "$profile" in T1) ;; *) exit 2;; esac', s)
        self.assertNotIn("K0|A1|A2", s)
        self.assertIn('if [[ "$profile" == T1 ]]; then\n  cmp "$accepted" "$out/final.config"', s)

    def test_base_drift_refused(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "build.sh"
            p.write_bytes(d.BUILD.read_bytes() + b"# drift\n")
            old = d.BUILD
            d.BUILD = p
            try:
                with self.assertRaises(SystemExit) as e:
                    d.derive()
                self.assertIn("VARIANT_BASE_DRIFT", str(e.exception))
            finally:
                d.BUILD = old

    def test_missing_anchor_refused(self):
        old_edits = d.EDITS
        d.EDITS = old_edits + (("NO_SUCH_ANCHOR\n", "x"),)
        try:
            with self.assertRaises(SystemExit) as e:
                d.derive()
            self.assertIn("VARIANT_ANCHOR", str(e.exception))
        finally:
            d.EDITS = old_edits


if __name__ == "__main__":
    unittest.main()
