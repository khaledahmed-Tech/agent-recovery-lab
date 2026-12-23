import os
from .contracts import CRASH_CODE, CRASH_MARKER

def after_commit(scenario, phase):
    if scenario.crash and phase == 'first':
        print(CRASH_MARKER, flush=True)
        os._exit(CRASH_CODE)  # Only called inside the experiment worker process.
