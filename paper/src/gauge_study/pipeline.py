"""Run every step and write results.json and the figures."""
import json
from pathlib import Path

from gauge_study.steps import analytic, endtoend, figures, montecarlo


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    results = {"analytic": analytic.run(), "montecarlo": montecarlo.run(), "endtoend": endtoend.run()}
    text = json.dumps(results, indent=2)
    (root / "results.json").write_text(text + "\n")
    figures.run(json.loads(text), root / "figures")
    print(text)


if __name__ == "__main__":
    main()
