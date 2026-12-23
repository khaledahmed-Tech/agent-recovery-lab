"""Local, serialized identity experiment. A different child executes each attempt."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import platform
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

from aeil import target, oracle
from audit import audit, analyze, fingerprints, load_report

ROOT = Path(__file__).resolve().parent
SCHEDULE = ("112", "123", "111", "121", "122")


def run_case(pattern):
    from aeil.contracts import BY_NAME
    with TemporaryDirectory(prefix="retry-identity-") as tmp:
        directory = Path(tmp)
        target.initialize(directory, BY_NAME["crash_idempotent"])
        uri = (directory / 'target.sqlite').as_uri() + '?mode=ro'
        with closing(sqlite3.connect(uri, uri=True)) as db:
            index = db.execute("SELECT sql FROM sqlite_master WHERE name='one_action'").fetchone()[0]
        record = dict(pattern=pattern, index=index, before=oracle.inspect(directory), steps=[])
        for label, digit in zip(("A1", "A2", "B1"), pattern, strict=True):
            key = "K" + digit
            stage = "first" if label == "A1" else "resume"
            child = subprocess.run(
                [sys.executable, "-E", "-s", "-B", str(ROOT / "worker.py"), tmp, stage, key],
                cwd=ROOT, text=True, encoding="utf-8", capture_output=True, timeout=15,
            )
            step = dict(label=label, key=key, exit=child.returncode, stdout=child.stdout,
                        stderr=child.stderr, target=oracle.inspect(directory))
            record["steps"].append(step)
            if child.returncode != (73 if label == "A1" else 0):
                raise RuntimeError(f"Unexpected exit at {pattern}/{label}: {child.stderr}")
        record["analysis"] = analyze(record)
        return record


def run():
    source = fingerprints()
    cases = [run_case(pattern) for pattern in SCHEDULE]
    report = {
        "experiment": "E008",
        "environment": dict(system=platform.system(), python=platform.python_version(),
                            sqlite=sqlite3.sqlite_version),
        "sha256": source,
        "cases": cases,
    }
    audit(report)
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--out", type=Path, help="Fresh report path")
    group.add_argument("--check", type=Path, help="Check a captured report without rerunning workers")
    args = ap.parse_args()
    if args.out is not None:
        if args.out.exists():
            ap.error("Choose a fresh output path")
        report = run()
        with args.out.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(report, f, indent=2)
            f.write("\n")
        report = load_report(args.out)
    else:
        report = load_report(args.check)
    print(json.dumps(audit(report), indent=2))
