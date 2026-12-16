"""Figures and the calibration table for the paper, built from results.json."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from gauge_study.steps.analytic import false_alarm

STYLE = {
    "Any flip": ("#B45309", "-", "o"),
    "Majority of 3": ("#64748B", "--", "s"),
    "Majority of 5": ("#1F2937", "-.", "D"),
    "Flip, confirm with 3": ("#2563EB", ":", "^"),
    "Flip, confirm with 5": ("#1D4ED8", "-", "v"),
}


def _save(fig, out: Path, name: str) -> None:
    fig.tight_layout()
    fig.savefig(out / name, metadata={"CreationDate": None})
    plt.close(fig)


def _false_alarm(out: Path) -> None:
    fig, ax = plt.subplots(figsize=(5.4, 3.1))
    xs = list(range(41))
    for p, style in ((0.99, ":"), (0.95, "--"), (0.9, "-"), (0.8, "-.")):
        ax.plot(xs, [false_alarm(x, p) for x in xs], style, label=f"pass probability {p:.2f}")
    ax.set(xlabel="Number of flaky cases in the suite", ylabel="P(false alarm)", ylim=(0, 1.02))
    ax.legend(frameon=False, fontsize=8)
    _save(fig, out, "false_alarm.pdf")


def _calibration(results: dict, out: Path) -> None:
    fig, ax = plt.subplots(figsize=(5.4, 3.1))
    xs = list(range(33))
    ax.plot(xs, [false_alarm(x) for x in xs], color="#1D4ED8", label="Closed-form prediction")
    rows = results["calibration"]
    m = [int(k) for k in rows]
    y = [r["rate"] for r in rows.values()]
    err = [[r["rate"] - r["wilson95"][0] for r in rows.values()],
           [r["wilson95"][1] - r["rate"] for r in rows.values()]]
    ax.errorbar(m, y, yerr=err, fmt="o", color="#B45309", capsize=3, label="Measured through Gauge (95% CI)")
    ax.set(xlabel="Flaky cases out of 50 (each passes 90% of the time)", ylabel="P(false alarm)", ylim=(0, 1.02))
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    _save(fig, out, "calibration.pdf")

    lines = [r"\begin{table}[ht]\centering",
             r"\caption{A/A comparisons through the unmodified Gauge service; 300 comparisons per row.}\label{tab:e2e}",
             r"\begin{tabular}{rrrrc}\toprule",
             r"Flaky cases & Predicted & False alarms & Measured & 95\% Wilson CI\\ \midrule"]
    for k, r in rows.items():
        lo, hi = (100 * v for v in r["wilson95"])
        lines.append(f"{k} & {100 * r['predicted']:.1f}\\% & {r['alarms']} / {r['pairs']} & "
                     f"{100 * r['rate']:.1f}\\% & {lo:.1f}--{hi:.1f}\\%\\\\")
    lines += [r"\bottomrule\end{tabular}", r"\end{table}"]
    (out.parent / "tab_calibration.tex").write_text("\n".join(lines) + "\n")


def _tradeoff(results: dict, out: Path) -> None:
    fig, ax = plt.subplots(figsize=(5.4, 3.3))
    offsets = {"Any flip": (10, -4), "Majority of 3": (10, 2), "Majority of 5": (-8, 12),
               "Flip, confirm with 3": (16, 4), "Flip, confirm with 5": (16, -10)}
    for name, r in results["exact"]["rules"].items():
        color, _, marker = STYLE[name]
        ax.scatter(r["expected_calls"], r["false_alarm"], color=color, marker=marker, s=42, zorder=3)
        dx, dy = offsets[name]
        ax.annotate(f"{name}\nrecall {100 * r['recall']:.1f}%", (r["expected_calls"], r["false_alarm"]),
                    xytext=(dx, dy), textcoords="offset points", fontsize=7.5,
                    ha="right" if dx < 0 else "left", va="center")
    ax.set(xlabel="Expected model calls (unchanged 50-case suite)", ylabel="P(false alarm), log scale",
           yscale="log", xlim=(60, 560), ylim=(0.004, 1.3))
    ax.set_yticks([0.01, 0.1, 1], labels=["1%", "10%", "100%"])
    _save(fig, out, "tradeoff.pdf")


def _lines(x, series: dict, out: Path, name: str, **axes) -> None:
    fig, ax = plt.subplots(figsize=(6.2, 3.1))
    for rule, ys in series.items():
        color, style, marker = STYLE[rule]
        ax.plot(x, ys, color=color, linestyle=style, marker=marker, markersize=4,
                markevery=max(1, len(x) // 6), label=rule)
    ax.set(**axes)
    if axes.get("yscale") == "log":
        ax.set_yticks([0.01, 0.1, 1], labels=["1%", "10%", "100%"])
    ax.legend(frameon=False, fontsize=7.5, loc="center left", bbox_to_anchor=(1.01, 0.5))
    _save(fig, out, name)


def run(results: dict, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 9})
    _false_alarm(out)
    _calibration(results, out)
    _tradeoff(results, out)
    e = results["exact"]
    _lines(e["candidate_pass_probability"], e["recall_curve"], out, "severity.pdf",
           xlabel="Candidate pass probability $c$ (baseline = 1.0)", ylabel="P(case is reported)", ylim=(-0.03, 1.03))
    _lines(e["degraded_run_probability"], e["correlated_false_alarm"], out, "correlated.pdf",
           xlabel=r"Probability that a run is degraded, $\varepsilon$", ylabel="P(false alarm), log scale",
           yscale="log", ylim=(0.004, 1.3))
