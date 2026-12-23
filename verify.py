"""Cross-check saved or freshly executed observations without launching a worker."""
import argparse
import json
from pathlib import Path

from audit import audit as check_identity, load_report, same
from late_commit.experiment import audit as check_timeout

SAVED = Path(__file__).resolve().parent / "evidence"


def verify(timeout, identity):
    http = load_report(timeout)
    ids = load_report(identity)
    observations = check_timeout(http)
    identity_summary = check_identity(ids)
    reference_http = load_report(SAVED / "timeout.json")
    reference_ids = load_report(SAVED / "run.json")
    check_timeout(reference_http)
    check_identity(reference_ids)
    same(http["runs"], reference_http["runs"], "HTTP observations differ")
    same(ids["cases"], reference_ids["cases"], "Identity observations differ")
    series = {}
    for row in http["runs"]:
        counts = [len(row[k]["tickets"]) for k in ("initial", "before_release", "target")]
        same(counts, series.setdefault(row["case"], counts), "Round disagreement")
    same(series, {"lookup_retry": [0, 1, 2], "atomic_retry": [0, 1, 1],
                  "reconcile": [0, 0, 1], "no_receipt": [0, 0, 1]}, "Unexpected counts")
    return dict(http_observations=observations, tickets=series, identity=identity_summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=Path, default=SAVED / "timeout.json")
    parser.add_argument("--identity", type=Path, default=SAVED / "run.json")
    args = parser.parse_args()
    print(json.dumps(verify(args.timeout, args.identity), indent=2))
