"""Check observations, sensitivity to bad evidence and the actual worker path."""
from copy import deepcopy
import itertools
import unittest
from pathlib import Path
import tempfile
import subprocess
import sys

import audit
import e008

ROOT = Path(__file__).resolve().parent
REPORT = audit.load_report(ROOT / "evidence" / "run.json")


class IdentityTests(unittest.TestCase):
    def test_all_key_partitions_included(self):
        partitions = set()
        for keys in itertools.product("xyz", repeat=3):
            canonical = {}
            partitions.add("".join(canonical.setdefault(k, str(len(canonical)+1)) for k in keys))
        self.assertEqual(set(e008.SCHEDULE), partitions)
        self.assertEqual(len(e008.SCHEDULE), 5)

    def test_two_misleading_totals(self):
        summary = audit.audit(REPORT)
        self.assertEqual(summary["false_accepts"], ["121", "122"])
        self.assertEqual(summary["one_per_request_pass"], ["112"])

    def test_exact_repeat_on_this_host(self):
        self.assertEqual(e008.run()["cases"], REPORT["cases"])

    def test_never_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            dest = Path(directory) / "result.json"
            dest.write_bytes(b"keep")
            r = subprocess.run([sys.executable, "-B", str(ROOT/"e008.py"), "--out", str(dest)],
                               capture_output=True, timeout=10)
            self.assertNotEqual(r.returncode, 0)
            self.assertEqual(dest.read_bytes(), b"keep")

    def test_duplicate_json_field(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_bytes(b'{"cases":[], "cases":[]}')
            with self.assertRaisesRegex(ValueError, "Repeated JSON key"):
                audit.load_report(path)

    def test_detect_altered_evidence(self):
        patches = [
            ("source", ("sha256", "worker.py"), "unknown"),
            ("experiment", ("experiment",), "E007"),
            ("initial", ("cases", 0, "before", "effects"), ["K1"]),
            ("no_index", ("cases", 0, "index"), ""),
            ("label", ("cases", 0, "steps", 1, "label"), "B1"),
            ("key", ("cases", 0, "steps", 1, "key"), "K2"),
            ("marker", ("cases", 0, "steps", 0, "stdout"), ""),
            ("exit", ("cases", 0, "steps", 0, "exit"), 0),
            ("policy_type", ("cases", 0, "steps", 0, "target", "allowed"), True),
            ("extra_effect", ("cases", 0, "steps", 1, "target", "effects"), ["K1", "K1"]),
            ("wrong_origin", ("cases", 3, "steps", 1, "target", "effects"), ["K1"]),
            ("missing_attempt", ("cases", 4, "steps", 2, "target", "attempts"), ["K1", "K2"]),
            ("effect_reorder", ("cases", 4, "steps", 2, "target", "effects"), ["K2", "K1"]),
            ("false_success", ("cases", 3, "analysis", "request_check"), True),
            ("redistributed", ("cases", 3, "analysis", "by_request"), {"A":1,"B":1}),
            ("missing_case", ("cases",), REPORT["cases"][:-1]),
            ("copy_case", ("cases", 3), REPORT["cases"][4]),
        ]
        for name, path, value in patches:
            with self.subTest(name=name):
                candidate = deepcopy(REPORT)
                obj = candidate
                for key in path[:-1]:
                    obj = obj[key]
                obj[path[-1]] = value
                with self.assertRaises(ValueError):
                    audit.audit(candidate)


if __name__ == "__main__":
    unittest.main()
