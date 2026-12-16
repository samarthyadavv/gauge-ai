"""Exercise the database queue with the real worker and deterministic provider."""

import json
import os
import platform
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
from threading import Barrier
from time import perf_counter, process_time

import pytest
from sqlalchemy import select

from app.db import Dataset, Result, Run, Session, engine, now, uid
from app.grading import percentile
from app.worker import claim, execute, recover_stale


def enqueue(dataset, count):
    # Keep HTTP admission, rate limiting and fixture creation outside the timer.
    with Session.begin() as s:
        data = s.get(Dataset, dataset)
        ids = [uid() for _ in range(count)]
        first = now()
        for index, rid in enumerate(ids):
            s.add(
                Run(
                    id=rid,
                    idempotency_key=rid,
                    request_digest=rid,
                    dataset_id=data.id,
                    dataset_name=data.name,
                    fingerprint=data.fingerprint,
                    snapshot=data.cases,
                    name="Queue exercise",
                    provider="mock",
                    model="deterministic-v1",
                    created=first + timedelta(milliseconds=index),
                )
            )
    return ids


def test_worker_dies_during_second_generation(dataset):
    (rid,) = enqueue(dataset, 1)
    # No cleanup in the child. Only the first result should have been committed.
    script = """
import os, sys
from app import worker
from app.provider import generate

def crash_on_second(run, prompt):
    if prompt == run.snapshot[1]["prompt"]:
        os._exit(42)
    return generate(run, prompt)

worker.generate = crash_on_second
rid = worker.claim()
if rid == sys.argv[1]:
    worker.execute(rid)
"""
    child = subprocess.run(
        [sys.executable, "-c", script, rid],
        env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1])},
        check=False,
        timeout=30,
    )
    assert child.returncode == 42
    with Session.begin() as s:
        run = s.get(Run, rid)
        assert run.status == "running"
        run.heartbeat = now() - timedelta(minutes=4)
    recover_stale()
    recover_stale()
    assert claim() is None
    with Session() as s:
        assert s.get(Run, rid).status == "interrupted"
        assert s.execute(select(Result.position, Result.passed)).all() == [(0, True)]


@pytest.mark.skipif(engine.dialect.name != "postgresql", reason="requires SKIP LOCKED")
def test_claim_skips_locked_head_then_recovers_it(dataset):
    head, second = enqueue(dataset, 2)
    # Release the row lock before joining the thread, even on timeout.
    with ThreadPoolExecutor(max_workers=1) as pool, Session.begin() as s:
        s.scalar(select(Run).where(Run.id == head).with_for_update())
        assert pool.submit(claim).result(timeout=10) == second
    assert claim() == head
    assert claim() is None


def drain(start):
    start.wait(timeout=15)
    samples = []
    while True:
        before = perf_counter()
        rid = claim()
        claimed = perf_counter()
        if rid is None:
            return samples
        execute(rid)
        samples.append(
            (rid, (claimed - before) * 1000, (perf_counter() - before) * 1000)
        )


def distribution(values):
    return {f"p{p}": percentile(values, p / 100) for p in (50, 95, 99)}


def test_concurrent_queue_drain(dataset):
    workers = int(os.environ.get("GAUGE_THREADS", "4"))
    batches = int(os.environ.get("GAUGE_BATCHES", "1"))
    assert 1 <= workers <= 8 and 1 <= batches <= 200
    wall = cpu = 0.0
    claims, services = [], []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for _ in range(batches):
            expected = enqueue(dataset, 8)
            start = Barrier(workers + 1)
            futures = [pool.submit(drain, start) for _ in range(workers)]
            before, cpu_before = perf_counter(), process_time()
            start.wait(timeout=15)
            samples = [sample for f in futures for sample in f.result(timeout=60)]
            wall += perf_counter() - before
            cpu += process_time() - cpu_before
            assert sorted(rid for rid, _, _ in samples) == sorted(expected)
            with Session() as s:
                statuses = s.scalars(select(Run.status).where(Run.id.in_(expected)))
                assert list(statuses) == ["completed"] * len(expected)
                results = s.execute(
                    select(Result.run_id, Result.position, Result.passed).where(
                        Result.run_id.in_(expected)
                    )
                )
                assert sorted(results) == sorted(
                    (rid, pos, True) for rid in expected for pos in (0, 1)
                )
            claims.extend(sample[1] for sample in samples)
            services.extend(sample[2] for sample in samples)

    report = {
        "database": engine.dialect.name,
        "database_version": engine.dialect.server_version_info,
        "python": platform.python_version(),
        "threads": workers,
        "batches": batches,
        "runs": len(services),
        "wall_seconds": round(wall, 4),
        "process_cpu_seconds": round(cpu, 4),
        "runs_per_second": round(len(services) / wall, 2),
        "claim_ms": distribution(claims),
        "claim_through_completion_ms": distribution(services),
    }
    if sys.platform == "linux":
        from resource import RUSAGE_SELF, getrusage

        report["pytest_peak_rss_kib"] = getrusage(RUSAGE_SELF).ru_maxrss
    print(json.dumps(report, sort_keys=True))
