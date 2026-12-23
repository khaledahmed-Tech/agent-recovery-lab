"""Validate the five exact E008 schedules, independently of any browser display."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PINNED = {
    "PROTOCOL.md": "3c35073539b55ea2a70be9d718ddd0c82e17c53b2a4cff691223ca337a0ea597",
    "aeil/__init__.py": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "aeil/target.py": "c8ecfdb4d42d3d19e91543278a3900e2f06b7901025c2a46ed92571b300970c1",
    "aeil/contracts.py": "5aeda6cd26b6aa189b37a1a6d4e24a6333e3bed81c771ddc7c3e2740ac2b141b",
    "aeil/oracle.py": "0647be1d4c12fd1641cc78158382a487aa96620efe6e1a3b0ee739d15ef84bd6",
    "aeil/faults.py": "ae16bf85e540a7bffdb202c982cc246ffa9073988fd6afb8b16351ce0e3d050d",
}
# Explicit expectations on step-level writes. The controller never reads this table to choose a key.
EXPECTED = {"112": [1, 0, 1], "123": [1, 1, 1], "111": [1, 0, 0],
            "121": [1, 1, 0], "122": [1, 1, 0]}


def require(ok, problem):
    if not ok:
        raise ValueError(problem)


def same(observed, expected, tag):
    # Retain the distinction between JSON true, 1 and 1.0.
    def canon(x):
        return json.dumps(x, sort_keys=True, allow_nan=False)
    require(canon(observed) == canon(expected), tag)


def load_report(path):
    def unique(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), "Repeated JSON key")
        return result
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def fingerprints():
    result = {}
    for name in (*PINNED, "worker.py", "e008.py", "audit.py"):
        digest = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        if name in PINNED:
            require(digest == PINNED[name], f"Baseline changed: {name}")
        result[name] = digest
    return result


def analyze(row):
    pattern = row["pattern"]
    require(pattern in EXPECTED, "Unknown schedule")
    same(row["before"], dict(effects=[], attempts=[], allowed=1), "Target must start empty")
    same(row["index"], "CREATE UNIQUE INDEX one_action ON effects(action)", "Index mismatch")
    require(len(row["steps"]) == 3, "Expected exactly three steps")
    previous = row["before"]["effects"]
    attempts = []
    writes = []
    counts = {"A": 0, "B": 0}
    for pos, step in enumerate(row["steps"]):
        label = ("A1", "A2", "B1")[pos]
        key = "K" + pattern[pos]
        attempts.append(key)
        require(set(step) == {"key", "label", "exit", "stdout", "stderr", "target"}, "Step schema")
        same([step["label"], step["key"]], [label, key], "Step identity")
        expected_exit = [73, "INJECTED_EXIT_AFTER_COMMITTED_EFFECT\n", ""] if pos == 0 else [0, "CALL_RETURNED\n", ""]
        same([step["exit"], step["stdout"], step["stderr"]], expected_exit, "Worker observations")
        snapshot = step["target"]
        current = snapshot["effects"]
        same(snapshot, dict(attempts=attempts, effects=current, allowed=1), "Attempt list or policy")
        require(current == previous or current == previous + [key], "Unexpected row delta")
        delta = len(current) - len(previous)
        writes.append(delta)
        counts[label[0]] += delta
        previous = current
    same(writes, EXPECTED[pattern], "Unexpected per-step writes")
    return dict(inserted=writes, by_request=counts, total=len(previous),
                total_check=len(previous) == 2, request_check=counts == {"A": 1, "B": 1})


def audit(report):
    require(set(report) == {"experiment", "environment", "cases", "sha256"}, "Report schema")
    same(report["experiment"], "E008", "Wrong experiment")
    env = report["environment"]
    require(set(env) == {"python", "sqlite", "system"} and
            all(type(value) is str and value.strip() for value in env.values()), "Missing environment")
    same(report["sha256"], fingerprints(), "Source mismatch")
    same([case["pattern"] for case in report["cases"]], list(EXPECTED), "Incomplete or reordered set")
    false_accepts, per_request, aggregate = [], [], []
    for case in report["cases"]:
        require(set(case) == {"pattern", "before", "index", "steps", "analysis"}, "Case schema")
        a = analyze(case)
        same(case["analysis"], a, "Changed analysis")
        if a["request_check"]:
            per_request.append(case["pattern"])
        if a["total_check"]:
            aggregate.append(case["pattern"])
            if not a["request_check"]:
                false_accepts.append(case["pattern"])
    same([per_request, aggregate, false_accepts],
         [["112"], ["112", "121", "122"], ["121", "122"]], "Unexpected classification")
    return dict(experiment="E008", evidence_check="passed", schedules=len(report["cases"]),
                worker_exits=sum(len(c["steps"]) for c in report["cases"]),
                count_only_pass=aggregate, one_per_request_pass=per_request, false_accepts=false_accepts)
