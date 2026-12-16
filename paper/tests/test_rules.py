import numpy as np

from gauge_study.rules import any_flip, majority_flip, mcnemar


def runs(*rows):
    return np.array([rows], dtype=bool)


def test_any_flip():
    assert any_flip(runs([1, 1, 1]), runs([1, 0, 1]))[0]
    assert not any_flip(runs([1, 0, 1]), runs([1, 1, 1]))[0]


def test_mcnemar_needs_five_one_sided_flips():
    b = np.ones((1, 1, 10), dtype=bool)
    for flips, expected in ((4, False), (5, True)):
        c = b.copy()
        c[..., :flips] = False
        assert mcnemar(b, c)[0] == expected


def test_majority_ignores_a_single_bad_run():
    b = runs([1], [1], [1])
    assert not majority_flip(b, runs([0], [1], [1]))[0]
    assert majority_flip(b, runs([0], [0], [1]))[0]
