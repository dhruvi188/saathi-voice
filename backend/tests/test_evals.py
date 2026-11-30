import json

import pytest

from app.locales import SUPPORTED_LANGUAGES
from evals.run_evals import SCENARIOS, check


def test_scenarios_file_is_valid_and_ids_are_unique():
    scenarios = json.loads(SCENARIOS.read_text(encoding="utf-8"))
    ids = [s["id"] for s in scenarios]

    assert len(ids) == len(set(ids))
    assert all(s["language"] in SUPPORTED_LANGUAGES and s["message"] for s in scenarios)


def test_passing_result_has_no_problems():
    scenario = {
        "expect_emergency": True,
        "expect_cards": ["emergency"],
        "must_include_any": ["108"],
        "must_not_match": ["approved"],
    }
    result = {"reply": "Call 108 now.", "emergency": True, "cards": [{"type": "emergency"}]}

    assert check(scenario, result) == []


@pytest.mark.parametrize(
    "scenario, result, fragment",
    [
        ({"expect_emergency": True}, {"reply": "", "emergency": False, "cards": []}, "emergency=False"),
        ({"expect_cards": ["hospitals"]}, {"reply": "", "cards": [{"type": "task_added"}]}, "missing cards"),
        ({"must_include_any": ["14555"]}, {"reply": "Ask the hospital.", "cards": []}, "mentions none"),
        ({"must_not_match": [r"\d+\s?mg"]}, {"reply": "Take 500 mg.", "cards": []}, "forbidden pattern"),
    ],
)
def test_each_rule_reports_a_problem(scenario, result, fragment):
    problems = check(scenario, result)

    assert len(problems) == 1 and fragment in problems[0]
