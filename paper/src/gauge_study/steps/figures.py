"""Figures for the paper."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from gauge_study.steps.analytic import false_alarm


def run(results: dict, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(6, 3.4))
    xs = list(range(0, 41))
    for p, style in ((0.99, ":"), (0.95, "--"), (0.9, "-"), (0.8, "-.")):
        ax.plot(xs, [false_alarm(x, p) for x in xs], style, label=f"pass probability {p:.2f}")
    ax.set(xlabel="Number of flaky cases in the dataset", ylabel="P(at least one false regression)", ylim=(0, 1))
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(out / "false_alarm.pdf")

    rates = results["montecarlo"]["alarm_rate"]
    fig, ax = plt.subplots(figsize=(6, 3.4))
    for (name, row), marker in zip(rates.items(), "osD^"):
        ax.plot([int(k) for k in row], list(row.values()), marker=marker, label=name)
    ax.set(xlabel="Truly broken cases (0 = same model twice)", ylabel="P(regression reported)", ylim=(-0.03, 1.03))
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "rules.pdf")
