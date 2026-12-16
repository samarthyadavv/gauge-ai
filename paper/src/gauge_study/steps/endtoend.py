"""A/A test through Gauge's real API, worker, grader and compare endpoint.
Only the model call is replaced, by a seeded stochastic responder."""
import os
import random
import sys
import tempfile
import uuid
from pathlib import Path
from unittest.mock import patch

from scipy.stats import binomtest

from gauge_study.steps.analytic import false_alarm

N_CASES, N_FLAKY, PAIRS = 50, 10, 300


def run(pairs: int = PAIRS, n_flaky: int = N_FLAKY) -> dict:
    db = Path(tempfile.mkdtemp()) / "gauge_study.db"
    key = "study-only-operator-key-with-more-than-32-characters"
    os.environ["ADMIN_KEY"] = key
    os.environ["DATABASE_URL"] = f"sqlite:///{db}"
    sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "backend"))
    from fastapi.testclient import TestClient

    from app import worker
    from app.db import init_db
    from app.main import app, run_attempts

    init_db()
    rng = random.Random(20261216)

    def stochastic(run_, prompt):
        i = int(prompt.split()[-1])
        ok = i >= n_flaky or rng.random() < 0.9
        return {"output": "yes" if ok else "no", "input_tokens": 0, "output_tokens": 0,
                "latency_ms": 0.0, "cost_usd": 0.0}

    alarms = 0
    with TestClient(app, headers={"Authorization": "Bearer " + key}) as client, \
            patch.object(worker, "generate", stochastic):
        r = client.post("/api/datasets", json={"name": "A/A", "cases": [
            {"prompt": f"case {i}", "expected": "yes", "match": "exact"} for i in range(N_CASES)]})
        r.raise_for_status()
        dataset = r.json()["id"]

        def one_run() -> str:
            run_attempts.clear()
            r = client.post("/api/runs", headers={"Idempotency-Key": str(uuid.uuid4())},
                            json={"dataset_id": dataset, "name": "same model"})
            r.raise_for_status()
            rid = worker.claim()
            worker.execute(rid)
            return rid

        for _ in range(pairs):
            a, b = one_run(), one_run()
            r = client.get("/api/compare", params={"baseline": a, "candidate": b})
            r.raise_for_status()
            alarms += r.json()["regressions"] > 0

    ci = binomtest(alarms, pairs).proportion_ci(method="wilson")
    return {"pairs": pairs, "alarms": alarms, "rate": alarms / pairs,
            "wilson95": [ci.low, ci.high], "predicted": false_alarm(n_flaky)}
