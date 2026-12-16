"""Repeat the end-to-end A/A test at several flaky-case counts.
Each setting runs in its own process, because Gauge reads its database URL at import time."""
import json
import subprocess
import sys

COUNTS = (2, 5, 10, 20, 30)


def one(n_flaky: int) -> dict:
    code = (
        "import json,logging;logging.disable(logging.CRITICAL);"
        "from gauge_study.steps import endtoend;"
        f"print('RESULT '+json.dumps(endtoend.run(n_flaky={n_flaky})))"
    )
    out = subprocess.run([sys.executable, "-c", code], check=True, capture_output=True, text=True).stdout
    line = next(x for x in out.splitlines() if x.startswith("RESULT "))
    return json.loads(line[7:])


def run() -> dict:
    return {str(m): one(m) for m in COUNTS}
