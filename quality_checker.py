"""Offline, advisory-only quality review for fictional or sanitized incident notes.

This module uses small, explainable text checks. It does not connect to networks,
APIs, ServiceNow, employer systems, or production environments, and it performs
no operational actions.
"""

from __future__ import annotations

import argparse
import json
import re
from typing import Iterable


AREA_ORDER = (
    "completeness",
    "clarity",
    "impact",
    "evidence",
    "uncertainty",
    "escalation",
    "ownership",
    "next_steps",
)

LABELS = {
    "completeness": "[DETAILS NEEDED]",
    "clarity": "[CLARITY NEEDED]",
    "impact": "[IMPACT NEEDED]",
    "evidence": "[EVIDENCE NEEDED]",
    "uncertainty": "[UNCERTAINTY NEEDED]",
    "escalation": "[ESCALATION STATUS NEEDED]",
    "ownership": "[OWNER NEEDED]",
    "next_steps": "[NEXT STEP NEEDED]",
}

QUESTIONS = {
    "completeness": "What happened, when was it observed, and what is the current status?",
    "clarity": "Which vague terms can be replaced with specific, factual wording?",
    "impact": "What fictional or sanitized users, functions, or services were affected, and to what extent?",
    "evidence": "What sanitized observations, messages, logs, or measurements support the note?",
    "uncertainty": "Which statements are confirmed, and which remain assumptions or unknowns?",
    "escalation": "Was escalation needed, and what is its fictional or sanitized status?",
    "ownership": "Who owns the investigation or follow-up?",
    "next_steps": "What is the next action, and when should the next update occur?",
}

SUGGESTIONS = {
    "completeness": "Add the basic event, timing, and current-status details without guessing.",
    "clarity": "Replace vague wording with concise, observable facts.",
    "impact": "State the known impact or explicitly mark it as unknown.",
    "evidence": "Cite sanitized supporting observations or mark evidence as not yet available.",
    "uncertainty": "Label assumptions and unknowns instead of presenting them as confirmed facts.",
    "escalation": "Record whether escalation occurred or is still to be decided.",
    "ownership": "Name a fictional or sanitized owner, or mark ownership as unassigned.",
    "next_steps": "Record the next action and update point, or mark them as undecided.",
}


def _contains_any(text: str, phrases: Iterable[str]) -> bool:
    return any(phrase in text for phrase in phrases)


def _unsupported_assumptions(note: str) -> list[str]:
    """Return causal or certainty claims that lack nearby qualification."""
    sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+", note) if part.strip()]
    causal_markers = (" because ", " caused by ", " due to ", " broke it", " confirmed that ", "root cause:", "root cause is")
    qualifiers = (
        "may",
        "might",
        "possibly",
        "suspect",
        "suspected",
        "appears",
        "seems",
        "unconfirmed",
        "not confirmed",
        "unknown",
        "investigating",
        "evidence shows",
        "log confirms",
        "verified",
    )
    unsupported = []
    for sentence in sentences:
        lowered = f" {sentence.lower()} "
        if _contains_any(lowered, causal_markers) and not any(re.search(r"\b" + re.escape(q) + r"\b", lowered) for q in qualifiers):
            unsupported.append(sentence)
    return unsupported


def _detect_areas(note: str, unsupported: list[str]) -> dict[str, bool]:
    lowered = note.lower()
    words = re.findall(r"\b[\w'-]+\b", note)

    vague_terms = ("someone", "something", "some issue", "later", "seems slow", "not working")
    completeness = len(words) >= 5
    clarity = completeness and not _contains_any(lowered, vague_terms)

    impact = _contains_any(
        lowered,
        (
            "impact",
            "affected",
            "unable to",
            "could not",
            "couldn't",
            "users",
            "sessions",
            "unavailable",
            "remained available",
        ),
    )
    evidence = completeness and _contains_any(
        lowered,
        ("log", "recorded", "observed", "error", "measurement", "metric", "reported", "trace"),
    )
    if unsupported:
        evidence = False

    uncertainty = completeness and (
        not unsupported
        or _contains_any(
            lowered,
            ("not confirmed", "unconfirmed", "unknown", "may", "might", "suspected", "investigating"),
        )
    )
    escalation = _contains_any(
        lowered,
        ("escalat", "reported to", "support lead", "support team", "coordinator"),
    )
    ownership = _contains_any(
        lowered,
        ("owner:", " owner is ", " owns ", "assigned to", "responsible team", "support team owns"),
    )
    next_step_stated = _contains_any(
        lowered,
        ("next step", "next action", "will examine", "will review", "will compare", "follow-up action"),
    )
    next_step_negated = bool(
        re.search(
            r"\b(?:no|without)\b[^.!?]{0,60}\b(?:next steps?|next action|follow-up action)\b",
            lowered,
        )
    )
    next_steps = next_step_stated and not next_step_negated

    return {
        "completeness": completeness,
        "clarity": clarity,
        "impact": impact,
        "evidence": evidence,
        "uncertainty": uncertainty,
        "escalation": escalation,
        "ownership": ownership,
        "next_steps": next_steps,
    }


def _improved_note(note: str, missing: list[str], unsupported: list[str], unknown: list[str] | None = None) -> str:
    sections = [f"Observed note: {note}" if note else "Observed note: [NO NOTE PROVIDED]"]
    for area in missing:
        if area in (unknown or []):
            sections.append(f"[EXPLICITLY UNKNOWN] {area}: {SUGGESTIONS[area]}")
        else:
            sections.append(f"{LABELS[area]} {SUGGESTIONS[area]}")
    if unsupported:
        sections.append(
            "[ASSUMPTION REVIEW NEEDED] Treat these statements as unconfirmed unless supporting "
            f"evidence is added: {' | '.join(unsupported)}"
        )
    return "\n".join(sections)


def _information_status(note: str, detected: dict[str, bool]) -> tuple[dict[str, str], list[str]]:
    """Classify documentation coverage, not truth or operational readiness."""
    lower = note.lower()
    unknown_patterns = {
        "impact": r"\bimpact\s*:?\s*(?:is |was )?(?:not yet known|unknown|undetermined)",
        "evidence": r"\b(?:no (?:supporting )?(?:logs?|evidence|traces?|measurements?)(?: available)?|evidence\s*:\s*(?:unknown|unavailable|pending))\b",
        "ownership": r"\b(?:owner\s*:\s*(?:unassigned|unknown|undecided)|no owner|ownership (?:is )?(?:unknown|unassigned))\b",
        "escalation": r"\bescalation\s*:?\s*(?:is |was )?(?:not recorded|unknown|undecided|pending)\b",
        "next_steps": r"\bnext (?:steps?|action)\s*:\s*(?:undecided|unknown|pending|not decided)\b",
        "uncertainty": r"\b(?:cause|trigger)\s*(?:is |:)?\s*(?:not (?:yet )?confirmed|unknown|unconfirmed)\b",
    }
    statuses = {area: "stated" if detected[area] else "missing" for area in AREA_ORDER}
    for area, pattern in unknown_patterns.items():
        if re.search(pattern, lower):
            statuses[area] = "explicitly_unknown"
    # An empty label is not a supplied value.
    for area, label in (("ownership", "owner"), ("next_steps", "next steps?"),
                        ("impact", "impact"), ("evidence", "evidence")):
        if re.search(r"\b" + label + r"\s*:[ \t]*(?:[.!?]|$)", lower, re.M):
            statuses[area] = "missing"
    # Require event, observation time, and current status separately.
    timing = bool(re.search(r"\b\d{1,2}:\d{2}\b|\b(?:today|yesterday)\b|\b\d{4}-\d{2}-\d{2}\b", lower))
    event = bool(re.search(r"\b(?:failed|failure|errors?|503|unavailable|slow|could not|unable to|returning)\b", lower))
    current = bool(re.search(r"\b(?:current status|status)\s*:|\b(?:remains?|remained|still|resolved|restored|investigating|ongoing)\b", lower))
    details = [name for name, present in (("event", event), ("observation_time", timing), ("current_status", current)) if not present]
    statuses["completeness"] = "missing" if details else "stated"
    return statuses, details


def check_note(note: str) -> dict[str, object]:
    """Review one fictional or sanitized note and return an advisory result."""
    if not isinstance(note, str):
        raise TypeError("note must be a string")

    observed = note.strip()
    unsupported = _unsupported_assumptions(observed)
    detected = _detect_areas(observed, unsupported)
    statuses, missing_details = _information_status(observed, detected)
    present = [area for area in AREA_ORDER if statuses[area] == "stated"]
    missing = [area for area in AREA_ORDER if statuses[area] == "missing"]
    unknown = [area for area in AREA_ORDER if statuses[area] == "explicitly_unknown"]
    follow_up = list(dict.fromkeys(missing + unknown))
    # A next action without an update point is documented but incomplete.
    update_point = bool(re.search(r"\b\d{1,2}:\d{2}\b|\b(?:in \d+ minutes?|before the next|by tomorrow)\b", re.split(r"next steps?\s*:|next action\s*:|will (?:review|examine|compare)", observed.lower())[-1]))
    if statuses["next_steps"] == "stated" and not update_point:
        follow_up = list(dict.fromkeys(follow_up + ["next_steps"]))

    word_count = len(re.findall(r"\b[\w'-]+\b", observed))
    if word_count < 3:
        quality_level = "INSUFFICIENT"
    elif not follow_up and not unsupported:
        quality_level = "GOOD"
    else:
        quality_level = "NEEDS_IMPROVEMENT"

    return {
        "observed_text": observed,
        "quality_level": quality_level,
        "areas_present": present,
        "missing_areas": missing,
        "unknown_areas": unknown,
        "area_status": statuses,
        "missing_details": missing_details,
        "follow_up_areas": follow_up,
        "unsupported_assumptions": unsupported,
        "clarification_questions": [QUESTIONS[area] for area in follow_up],
        "improvement_suggestions": [SUGGESTIONS[area] for area in follow_up],
        "proposed_improved_note": _improved_note(observed, follow_up, unsupported, unknown),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Offline advisory review of one fictional or sanitized incident note."
    )
    parser.add_argument("note", help="One fictional or sanitized incident note")
    args = parser.parse_args()
    print(json.dumps(check_note(args.note), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
