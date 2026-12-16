"""Exact case-level properties of each decision rule, including two-stage confirmation
and run-level (correlated) degradation. No simulation."""
from itertools import product
from math import prod

from scipy.stats import binom

N_CASES, N_FLAKY, P_FLAKY, P_BROKEN = 50, 10, 0.9, 0.1
RULES = {
    "Any flip": ("single", 1),
    "Majority of 3": ("majority", 3),
    "Majority of 5": ("majority", 5),
    "Flip, confirm with 3": ("twostage", 3),
    "Flip, confirm with 5": ("twostage", 5),
}


def majority(pb: float, pc: float, k: int) -> float:
    half = k // 2
    return float(binom.sf(half, k, pb) * binom.cdf(half, k, pc))


def flag(kind: str, k: int, pb: float, pc: float) -> float:
    """Probability that one case is reported, given its two pass probabilities."""
    if kind == "single":
        return pb * (1 - pc)
    if kind == "majority":
        return majority(pb, pc, k)
    return pb * (1 - pc) * majority(pb, pc, k)


def expected_calls(kind: str, k: int) -> float:
    if kind != "twostage":
        return 2 * N_CASES * k
    return 2 * N_CASES + 2 * k * N_FLAKY * P_FLAKY * (1 - P_FLAKY)


def false_alarm(kind: str, k: int, m: int = N_FLAKY) -> float:
    return 1 - (1 - flag(kind, k, P_FLAKY, P_FLAKY)) ** m


def _count_distribution(ps) -> list[float]:
    dist = [1.0]
    for p in ps:
        new = [0.0] * (len(dist) + 1)
        for i, w in enumerate(dist):
            new[i] += w * (1 - p)
            new[i + 1] += w * p
        dist = new
    return dist


def _majority_runs(base, cand) -> float:
    half = len(base) // 2
    return sum(_count_distribution(base)[half + 1 :]) * sum(_count_distribution(cand)[: half + 1])


def correlated_false_alarm(kind: str, k: int, eps: float, p_bad: float = 0.6) -> float:
    """A/A false alarm rate when each run is independently degraded with probability eps.
    A degraded run lowers every flaky case to p_bad at once. Exact, by enumerating run states."""
    runs = {"single": 2, "majority": 2 * k, "twostage": 2 + 2 * k}[kind]
    total = 0.0
    for state in product((False, True), repeat=runs):
        w = prod(eps if s else 1 - eps for s in state)
        if w == 0:
            continue
        p = [p_bad if s else P_FLAKY for s in state]
        if kind == "single":
            q = p[0] * (1 - p[1])
        elif kind == "majority":
            q = _majority_runs(p[:k], p[k:])
        else:
            q = p[0] * (1 - p[1]) * _majority_runs(p[2 : 2 + k], p[2 + k :])
        total += w * (1 - (1 - q) ** N_FLAKY)
    return total


def run() -> dict:
    rules = {
        name: {
            "false_alarm": false_alarm(kind, k),
            "recall": flag(kind, k, 1.0, P_BROKEN),
            "expected_calls": expected_calls(kind, k),
        }
        for name, (kind, k) in RULES.items()
    }
    severity = [i / 100 for i in range(0, 101, 5)]
    recall_curve = {
        name: [flag(kind, k, 1.0, pc) for pc in severity] for name, (kind, k) in RULES.items()
    }
    eps = [0.0, 0.01, 0.02, 0.05, 0.1]
    correlated = {
        name: [correlated_false_alarm(kind, k, e) for e in eps] for name, (kind, k) in RULES.items()
    }
    return {"rules": rules, "candidate_pass_probability": severity, "recall_curve": recall_curve,
            "degraded_run_probability": eps, "correlated_false_alarm": correlated}
