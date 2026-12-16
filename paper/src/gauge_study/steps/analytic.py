"""Closed-form false alarm probability of the any-flip rule."""
FLAKY_PASS = 0.9


def false_alarm(flaky: int, p: float = FLAKY_PASS) -> float:
    return 1 - (1 - p * (1 - p)) ** flaky


def run() -> dict:
    out = {}
    for n in (20, 50, 100):
        out[n] = {f"{f:.2f}": false_alarm(round(n * f)) for f in (0, 0.05, 0.1, 0.2, 0.4)}
    return {"flaky_pass_probability": FLAKY_PASS, "false_alarm": out}
