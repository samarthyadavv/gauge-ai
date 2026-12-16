import numpy as np
import pytest

from gauge_study.steps import analytic, exact


def test_any_flip_matches_closed_form():
    assert exact.false_alarm("single", 1) == pytest.approx(analytic.false_alarm(10))


@pytest.mark.parametrize("name", list(exact.RULES))
def test_no_degradation_matches_independent_case(name):
    kind, k = exact.RULES[name]
    assert exact.correlated_false_alarm(kind, k, 0.0) == pytest.approx(exact.false_alarm(kind, k))


@pytest.mark.parametrize("kind,k", [("majority", 3), ("majority", 5), ("twostage", 3), ("twostage", 5)])
def test_formula_matches_simulation(kind, k):
    rng = np.random.default_rng(7)
    n, pb, pc = 1_000_000, 0.9, 0.5
    hit = (rng.binomial(k, pb, n) > k // 2) & (rng.binomial(k, pc, n) <= k // 2)
    if kind == "twostage":
        hit &= (rng.random(n) < pb) & (rng.random(n) >= pc)
    assert hit.mean() == pytest.approx(exact.flag(kind, k, pb, pc), abs=0.004)
