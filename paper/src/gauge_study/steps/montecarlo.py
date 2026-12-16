"""False alarm rate and power of each decision rule, by simulation."""
import numpy as np

from gauge_study.rules import any_flip, majority_flip, mcnemar

N_CASES, N_FLAKY, TRIALS = 50, 10, 200_000
RULES = {
    "Any flip (Gauge today)": (any_flip, 1),
    "Exact McNemar, p<=0.05": (mcnemar, 1),
    "Majority of 3 runs": (majority_flip, 3),
    "Majority of 5 runs": (majority_flip, 5),
}


def probabilities(broken: int) -> tuple[np.ndarray, np.ndarray]:
    base = np.ones(N_CASES)
    base[:N_FLAKY] = 0.9
    cand = base.copy()
    if broken:
        cand[N_FLAKY : N_FLAKY + broken] = 0.1
    return base, cand


def alarm_rate(rule, repeats: int, broken: int, trials: int, seed: int) -> float:
    rng = np.random.default_rng(seed)
    pb, pc = probabilities(broken)
    hits, chunk = 0, 10_000
    for start in range(0, trials, chunk):
        size = (min(chunk, trials - start), repeats, N_CASES)
        b = rng.random(size, dtype=np.float32) < pb
        c = rng.random(size, dtype=np.float32) < pc
        hits += int(rule(b, c).sum())
    return hits / trials


def run(trials: int = TRIALS) -> dict:
    out = {}
    for name, (rule, repeats) in RULES.items():
        out[name] = {k: alarm_rate(rule, repeats, k, trials, seed=20261216 + k) for k in (0, 1, 3, 5, 10)}
    return {"cases": N_CASES, "flaky": N_FLAKY, "trials": trials, "alarm_rate": out}
