"""Run every step and write results.json and the figures."""
import json
from pathlib import Path

from gauge_study.steps import analytic, calibration, exact, figures, montecarlo


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    results = {"analytic": analytic.run(), "montecarlo": montecarlo.run(), "exact": exact.run(), "calibration": calibration.run()}
    results["endtoend"] = results["calibration"]["10"]
    text = json.dumps(results, indent=2)
    (root / "results.json").write_text(text + "\n")
    figures.run(json.loads(text), root / "figures")
    print(text)


if __name__ == "__main__":
    main()
