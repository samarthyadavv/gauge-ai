# When is a regression real?

Paper and experiments on false regression alarms in Gauge's run comparison. Read [paper.pdf](paper.pdf).

## Flow

```text
steps/analytic    closed-form false alarm rate
        |
steps/montecarlo  4 decision rules x 5 regression sizes, 200k trials each
        |
steps/endtoend    300 A/A comparisons through Gauge's real API and worker
        |
steps/figures     results.json -> figures/*.pdf
```

## Reproduce

No API key or network model is needed. From this directory:

```bash
uv sync
uv run pytest -q
uv run python -m gauge_study.pipeline
pdflatex paper.tex && pdflatex paper.tex
```

## Common issues

- `ModuleNotFoundError: app`: run from a full checkout of gauge-ai. The end-to-end step imports `../backend`.
- The pipeline prints a lot of request logs: those are Gauge's own logs from the end-to-end step.
- The end-to-end step takes a few minutes: it executes 600 real runs against SQLite.
