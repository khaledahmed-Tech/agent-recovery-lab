"""Keep the offline display consistent with the HTTP observations."""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parent


class ReplayTests(unittest.TestCase):
    def test_recorded_rows(self):
        page = (ROOT / "replay.html").read_text(encoding="utf-8")
        rows = json.loads(re.search(r"const rows=(.*);", page)[1])
        names = ["lookup_retry", "atomic_retry", "reconcile", "no_receipt"]
        runs = json.loads((ROOT / "evidence/timeout.json").read_bytes())["runs"]
        self.assertEqual(len(runs), 20)
        self.assertEqual(page.count("<button "), len(names))
        for name, row in zip(names, rows, strict=True):
            group = [run for run in runs if run["case"] == name]
            self.assertEqual(len(group), 5)
            for run in group:
                self.assertTrue(run["passed"])
                self.assertEqual(row, [
                    len(run["before_release"]["tickets"]),
                    len(run["target"]["tickets"]),
                    run["final_read"]["status"],
                    run["final_read"]["body"].get("count"),
                ])
