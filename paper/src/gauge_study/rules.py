"""Decision rules for calling a candidate run a regression."""
import numpy as np
from scipy.stats import binom


def any_flip(baseline: np.ndarray, candidate: np.ndarray) -> np.ndarray:
    """Gauge's current rule: at least one case passed before and fails now.
    Inputs are boolean arrays shaped (trials, repeats, cases); uses the first repeat."""
    return (baseline[:, 0] & ~candidate[:, 0]).any(axis=1)


def mcnemar(baseline: np.ndarray, candidate: np.ndarray, alpha: float = 0.05) -> np.ndarray:
    """One-sided exact McNemar test on the discordant pairs."""
    b, c = baseline[:, 0], candidate[:, 0]
    worse = (b & ~c).sum(axis=1)
    better = (~b & c).sum(axis=1)
    p = binom.sf(worse - 1, worse + better, 0.5)
    return (worse > 0) & (p <= alpha)


def majority_flip(baseline: np.ndarray, candidate: np.ndarray) -> np.ndarray:
    """At least one case whose majority vote over the repeats went from pass to fail."""
    k = baseline.shape[1]
    return ((baseline.sum(axis=1) * 2 > k) & (candidate.sum(axis=1) * 2 < k)).any(axis=1)
