# Reproduction record

The local check on 22 December 2026 used CPython 3.12.16, Linux and SQLite 3.55.0. It verified the packaged evidence, ran 11 tests and generated fresh observations using the README commands. All four cases repeated five times with the same ticket counts.

| Case | Early read | After decision, before release | Final database | Caller observes |
|---|---:|---:|---:|---|
| Retry, same ID | 0 | 1 | 2 | Duplicate |
| Retry, enforced unique ID | 0 | 1 | 1 | One |
| Wait | 0 | 0 | 1 | One |
| Wait, final read unavailable | 0 | 0 | 1 | Unknown |

The replay embeds the final outcomes for these four cases. To audit it, compare the final ticket list and client conclusion in each run in evidence/timeout.json. Recheck the replay whenever the experiment changes.

For the identity experiment, 112, 121 and 122 each produced two records. Only 112 served both requests. The digits indicate which key each call used, in order A1, A2, B1. The other two patterns assigned both records to A. To challenge a count-only check, compare the effect owner against the independent input schedule.

The test uses controlled delays and fixed actions. It cannot establish how often a timeout occurs in production or how a model would choose an action. No workflow framework is required or evaluated in this package.

## Replay checks

The release candidate adds a twelfth unit test that compares the four displayed data rows with all 20 HTTP observations. The optional command `python -B tools/browser_check.py` requires Playwright and locally installed Chromium and WebKit. It checks keyboard selection, both disclosures, visible counts and horizontal overflow at five widths. Verify visual clarity on a phone before website integration. A passing data check alone cannot verify layout.
