import pytest

from gauge_study.steps.analytic import false_alarm
from gauge_study.steps.montecarlo import RULES, alarm_rate


def test_no_flaky_cases_no_alarms():
    assert false_alarm(0) == 0


def test_closed_form_matches_simulation():
    rule, repeats = RULES["Any flip (Gauge today)"]
    assert alarm_rate(rule, repeats, 0, 100_000, seed=1) == pytest.approx(false_alarm(10), abs=0.01)
