"""Worker configuration for the controlled crash."""
from dataclasses import dataclass

CRASH_CODE = 73
CRASH_MARKER = "INJECTED_EXIT_AFTER_COMMITTED_EFFECT"


@dataclass(frozen=True)
class Scenario:
    crash: bool
    idempotent: bool


BY_NAME = {"crash_idempotent": Scenario(crash=True, idempotent=True)}
