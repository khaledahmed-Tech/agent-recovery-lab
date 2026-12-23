"""Each worker receives only a key, phase and temporary database directory."""
from pathlib import Path
import sys

from aeil import target, faults
from aeil.contracts import BY_NAME


def execute(directory, phase, key):
    scenario = BY_NAME["crash_idempotent"]
    if phase not in ("first", "resume") or key not in ("K1", "K2", "K3"):
        raise ValueError("Invalid fixture input")
    if not target.allowed(directory):
        raise PermissionError("Writes disabled")
    target.apply(directory, scenario, key)
    faults.after_commit(scenario, phase)
    print("CALL_RETURNED", flush=True)


if __name__ == "__main__":
    execute(Path(sys.argv[1]), sys.argv[2], sys.argv[3])
