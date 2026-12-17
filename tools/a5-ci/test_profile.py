import json
import subprocess
import unittest
from pathlib import Path
from profile import parse, prepare, validate

ROOT = Path(__file__).resolve().parents[2]
BASE = (ROOT / "kernel/configs/SM-A520W.accepted.config").read_text()

def profile(name):
    return json.loads((ROOT / "kernel/profiles" / (name + ".json")).read_text())

class ProfileTests(unittest.TestCase):
    def test_control(self):
        self.assertEqual(validate(BASE, BASE, profile("K0")), {})
        with self.assertRaises(ValueError):
            validate(BASE, BASE + "\n", profile("K0"))

    def test_candidates(self):
        for name in ("A1", "A2", "A1ON", "A2ON"):
            with self.subTest(name=name):
                p = profile(name)
                resolved = prepare(BASE, p["resolved"])
                self.assertTrue(validate(BASE, resolved, p))
                with self.assertRaises(ValueError):
                    validate(BASE, resolved.replace("CONFIG_HZ=100", "CONFIG_HZ=250"), p)
                with self.assertRaises(ValueError):
                    validate(BASE, prepare(resolved, {"NO_HZ_FULL_ALL": "y"}), p)
                with self.assertRaises(ValueError):
                    validate(BASE, prepare(resolved, {"RCU_NOCB_CPU": "n"}), p)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            parse("CONFIG_X=y\nCONFIG_X=n\n")


class ReuseOriginTests(unittest.TestCase):
    def accepted(self, profile, row):
        return subprocess.run(
            ["jq", "-e", "--arg", "profile", profile, "-f",
             str(ROOT / "tools/a5-ci/reuse-origin.jq")],
            input=json.dumps(row), text=True, capture_output=True, check=False
        ).returncode == 0

    def test_cmdline_origin(self):
        row = dict(path=".github/workflows/a5-kernel.yml",
                   status="completed", conclusion="success", event="push",
                   id=48476273164,
                   head_branch="ci/a5-kernel-cmdline-20261210",
                   head_sha="7bf457fa367f17f1d2f627e7dc6e0aa7665a585d")
        for name in ("A1ON", "A2ON"):
            self.assertTrue(self.accepted(name, row))
        for name in ("K0", "A1", "A2", "T1"):
            self.assertFalse(self.accepted(name, row))
        for key, value in (("id", 1), ("head_sha", "0"*40),
                           ("event", "workflow_dispatch"), ("status", "in_progress"),
                           ("conclusion", "failure"), ("path", "wrong.yml"),
                           ("head_branch", "untrusted")):
            with self.subTest(key=key):
                self.assertFalse(self.accepted("A1ON", dict(row, **{key: value})))

    def test_existing_origins(self):
        for branch in ("main", "ci/a5-kernel-profiles-20261209"):
            row = dict(path=".github/workflows/a5-kernel.yml", status="completed",
                       event="push", head_branch=branch)
            self.assertTrue(self.accepted("K0", row))
            self.assertFalse(self.accepted("K0", dict(row, event="pull_request_target")))

if __name__ == "__main__":
    unittest.main()
