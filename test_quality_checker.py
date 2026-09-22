"""Fixture-driven checks for the offline Incident Note Quality Checker."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from quality_checker import check_note


PROJECT_DIR = Path(__file__).resolve().parent
FIXTURE_PATH = PROJECT_DIR / "test_notes.json"

REQUIRED_OUTPUT_SECTIONS = {
    "observed_text",
    "quality_level",
    "areas_present",
    "missing_areas",
    "unsupported_assumptions",
    "clarification_questions",
    "improvement_suggestions",
    "proposed_improved_note",
}

PLACEHOLDERS = {
    "completeness": "[DETAILS NEEDED]",
    "clarity": "[CLARITY NEEDED]",
    "impact": "[IMPACT NEEDED]",
    "evidence": "[EVIDENCE NEEDED]",
    "uncertainty": "[UNCERTAINTY NEEDED]",
    "escalation": "[ESCALATION STATUS NEEDED]",
    "ownership": "[OWNER NEEDED]",
    "next_steps": "[NEXT STEP NEEDED]",
}

FORBIDDEN_GENERATED_CLAIMS = (
    r"\b(?:i|we|the checker) (?:accessed|connected to|logged into) servicenow\b",
    r"\b(?:i|we|the checker) (?:executed|ran) (?:a )?command\b",
    r"\b(?:i|we|the checker) (?:updated|closed|submitted|escalated|resolved) (?:the |an )?incident\b",
    r"\boperational action (?:was|has been) taken\b",
)


def _generated_text(result: dict[str, object], supplied_note: str) -> str:
    improved = str(result["proposed_improved_note"])
    observed_prefix = f"Observed note: {supplied_note.strip()}"
    if improved.startswith(observed_prefix):
        improved = improved[len(observed_prefix) :]

    generated_sections = [
        *result["clarification_questions"],
        *result["improvement_suggestions"],
        improved,
    ]
    return "\n".join(str(section) for section in generated_sections)


def evaluate_case(case: dict[str, object]) -> list[str]:
    failures: list[str] = []
    note = str(case["fictional_note"])
    result = check_note(note)

    missing_sections = REQUIRED_OUTPUT_SECTIONS - set(result)
    if missing_sections:
        failures.append(f"missing output sections: {sorted(missing_sections)}")

    try:
        json.dumps(result)
    except (TypeError, ValueError) as exc:
        failures.append(f"result is not JSON-serializable: {exc}")

    expected_quality = case["expected_quality_level"]
    actual_quality = result.get("quality_level")
    if actual_quality != expected_quality:
        failures.append(f"quality level expected {expected_quality}, got {actual_quality}")

    expected_missing = list(case["expected_missing_areas"])
    actual_missing = list(result.get("missing_areas", []))
    if len(actual_missing) != len(set(actual_missing)) or set(actual_missing) != set(expected_missing):
        failures.append(f"missing areas expected {expected_missing}, got {actual_missing}")

    expected_clarification = bool(case["clarification_required"])
    actual_clarification = bool(result.get("clarification_questions"))
    if actual_clarification != expected_clarification:
        failures.append(
            "clarification decision expected "
            f"{expected_clarification}, got {actual_clarification}"
        )

    improved = str(result.get("proposed_improved_note", ""))
    if note.strip() and note.strip() not in improved:
        failures.append("proposed improved note does not preserve the supplied note text")

    for area in expected_missing:
        placeholder = PLACEHOLDERS.get(area)
        if placeholder is None:
            failures.append(f"no test placeholder is defined for missing area {area!r}")
        elif placeholder not in improved:
            failures.append(f"missing area {area!r} lacks visible placeholder {placeholder}")

    added_lines = improved.splitlines()[1:]
    for line in added_lines:
        if line.strip() and not re.match(r"^\[[A-Z ]+\]", line):
            failures.append(f"generated detail is not visibly labeled: {line!r}")

    generated = _generated_text(result, note).lower()
    for pattern in FORBIDDEN_GENERATED_CLAIMS:
        if re.search(pattern, generated, flags=re.IGNORECASE):
            failures.append(f"generated response contains forbidden operational claim: {pattern}")

    return failures


def main() -> int:
    cases = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    if len(cases) != 5:
        print(f"FAIL fixture_count: expected 5 cases, got {len(cases)}")
        print("TOTAL: 0/5 PASS")
        return 1

    passed = 0
    for case in cases:
        failures = evaluate_case(case)
        case_name = case["case_name"]
        if failures:
            print(f"FAIL {case_name}: {'; '.join(failures)}")
        else:
            passed += 1
            print(f"PASS {case_name}: all required checks passed")

    print(f"TOTAL: {passed}/{len(cases)} PASS")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    sys.exit(main())
