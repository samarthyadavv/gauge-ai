# What happens when workers race or disappear?

The [queue tests](../backend/tests/test_worker_queue.py) exercise the existing [worker](../backend/app/worker.py) through its SQLAlchemy sessions. They run under the regular SQLite and PostgreSQL pytest steps in [Verify Gauge](../.github/workflows/ci.yml). The default smoke test drains eight runs. Correctness failures break CI. Timing varies with the host and has no pass threshold.

## Three checks

| Scenario | Controlled condition | Required outcome |
| --- | --- | --- |
| Competing workers | Release worker threads together against eight queued runs with two mock cases each | Every seeded ID is claimed once, every run completes and every case has one passing result. |
| Process death | Exit a child process during its second generation, then age its heartbeat by four minutes and run recovery twice | The first result survives. The run is interrupted and cannot be claimed again. |
| Locked head of queue | Hold a PostgreSQL row lock on the oldest job while a different session claims work | The second job is claimed while the lock is held. After release the original job is still eligible. SQLite skips this test. |

The crash case exercises a specific boundary between committed cases. It cannot establish exactly-once delivery to an external provider. Gauge leaves an ambiguous run interrupted so an operator can decide whether to pay for another attempt. See [the recovery policy](architecture.md#crashes-retries-and-cancellation).

## Reproduce

**Use a disposable database.** The existing test fixture drops and recreates tables for every test. Give each concurrent pytest invocation its own database. Run these commands sequentially from the repository root in a fresh shell.

```bash
cd backend
uv sync --frozen
export DATABASE_URL="sqlite:///$(mktemp -d)/queue_test.db"
uv run --frozen pytest -q tests/test_worker_queue.py
for t in 1 4 4 1 1 4; do
  GAUGE_THREADS=$t GAUGE_BATCHES=25 uv run --frozen pytest -q -s \
    tests/test_worker_queue.py::test_concurrent_queue_drain
done
```

For PostgreSQL, set `DATABASE_URL` to a dedicated disposable PostgreSQL database whose name contains `_test` before running the pytest commands. The tests need no provider credentials.

## Reading the measurements

Each trial drains 25 batches of eight runs in one pytest process. The script reports a JSON line per trial. Set `GAUGE_THREADS` from 1 to 8 and `GAUGE_BATCHES` from 1 to 200. Workers stop on an unsuccessful claim. In SQLite a lost race can reduce parallelism for the rest of that batch.

- `claim_ms` measures successful claim calls. `claim_through_completion_ms` starts at the same instant and ends when the worker finishes persisting the run. Both use linearly interpolated percentiles.
- `runs_per_second` divides completed runs by summed batch drain time, including unsuccessful final polls. Batch timing starts at barrier release and ends after all workers return. Seeding, verification queries, API admission, production polling delays and real model latency are excluded.
- `process_cpu_seconds` measures process CPU across those drain intervals. On Linux, `pytest_peak_rss_kib` covers the entire pytest process, including imports and fixture setup. Neither measures a separate database server.

## SQLite observations

Six successful trials on a shared Linux x86_64 sandbox with nine visible logical CPUs (AMD EPYC 9V74), tmpfs storage, SQLite 3.55.0 in WAL mode, Python 3.12.16 and SQLAlchemy 2.1.8. Each trial used the same application code at [bf1635f](https://github.com/samarthyadavv/gauge-ai/commit/bf1635f2254305080a4b1846a39c5fafb35bf8d3) and 200 mock runs. Times in the table are **claim through completion**.

| Threads | Runs/s | p50 ms | p95 ms | p99 ms | Process CPU s | Peak RSS KiB |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 35.44 | 9.69 | 108.08 | 138.25 | 5.0571 | 77248 |
| 4 | 42.69 | 22.54 | 132.88 | 250.84 | 5.1255 | 78704 |
| 4 | 37.21 | 26.12 | 146.36 | 405.48 | 6.1210 | 78348 |
| 1 | 69.24 | 9.94 | 27.97 | 75.28 | 2.8368 | 77260 |
| 1 | 36.63 | 19.22 | 67.22 | 225.78 | 5.3444 | 77052 |
| 4 | 37.87 | 27.40 | 114.49 | 349.16 | 5.7417 | 78536 |

All 1,200 runs had the expected results. Four threads had higher p95 service time in every trial than any one-thread trial. Throughput varied enough that these observations do not justify increasing concurrency. A p99 from 200 samples is especially sensitive to a few slow operations. Repeat on the intended PostgreSQL host with realistic provider latency before choosing a worker count.
