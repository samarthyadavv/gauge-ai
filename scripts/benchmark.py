"""Run from backend with uv run python ../scripts/benchmark.py."""
import platform
from statistics import median
from timeit import repeat

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.grading import grade

sample = '{"codes":[200,201,202],"active":true}'
case = {"expected": sample, "match": "json", "forbidden": ["error"]}
def run():
    return grade(sample, case)["passed"]

if __name__ == "__main__":
    assert run()
    times = repeat(run, number=1000, repeat=7)
    print(platform.python_version(), platform.machine())
    print(f"Median of seven batches of 1,000 calls: {median(times)*1000:.2f} µs/call")
