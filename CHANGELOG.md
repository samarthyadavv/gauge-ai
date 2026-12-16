# Changelog

## v0.1.0 · 2026-12-16

Compare two model runs on the same dataset and inspect every prompt that went from passing to failing.

- Added a [captioned walkthrough](docs/demo.mp4) using synthetic data.
- Added a [repeatable microbenchmark](scripts/benchmark.py) and documented local test results.
- 17 tests passed on SQLite and again on PostgreSQL 16. Statement coverage on SQLite was 88%.
