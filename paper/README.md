# When is a regression real?

Paper and experiments on false regression alarms in case-level LLM regression testing, using Gauge as the system under study. Read [paper.pdf](paper.pdf).

## Flow

```text
steps/analytic     closed-form false alarm rate of the single-run diff
        |
steps/montecarlo   dataset-level rules, including exact McNemar (200k trials)
        |
steps/exact        5 case-level rules: false alarms, recall, cost, severity, correlated runs
        |
steps/calibration  5 x 300 A/A comparisons through Gauge's real API and worker
        |              (each setting calls steps/endtoend in its own process)
steps/figures      results.json -> figures/*.pdf + tab_calibration.tex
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
- The pipeline takes several minutes (about 6.5 on 2 cores): it executes 3,000 real runs against SQLite.
