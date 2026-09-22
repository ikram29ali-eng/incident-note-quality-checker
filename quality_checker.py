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
    causal_markers = (" because ", " caused by ", " due to ", " broke it", " confirmed that ")
    qualifiers = (
        "may",
        "might",
        "possibly",
        "suspect",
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
        if _contains_any(lowered, causal_markers) and not _contains_any(lowered, qualifiers):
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


def _improved_note(note: str, missing: list[str], unsupported: list[str]) -> str:
    sections = [f"Observed note: {note}" if note else "Observed note: [NO NOTE PROVIDED]"]
    for area in missing:
        sections.append(f"{LABELS[area]} {SUGGESTIONS[area]}")
    if unsupported:
        sections.append(
            "[ASSUMPTION REVIEW NEEDED] Treat these statements as unconfirmed unless supporting "
            f"evidence is added: {' | '.join(unsupported)}"
        )
    return "\n".join(sections)


def check_note(note: str) -> dict[str, object]:
    """Review one fictional or sanitized note and return an advisory result."""
    if not isinstance(note, str):
        raise TypeError("note must be a string")

    observed = note.strip()
    unsupported = _unsupported_assumptions(observed)
    detected = _detect_areas(observed, unsupported)
    present = [area for area in AREA_ORDER if detected[area]]
    missing = [area for area in AREA_ORDER if not detected[area]]

    word_count = len(re.findall(r"\b[\w'-]+\b", observed))
    if word_count < 3:
        quality_level = "INSUFFICIENT"
    elif not missing and not unsupported:
        quality_level = "GOOD"
    else:
        quality_level = "NEEDS_IMPROVEMENT"

    return {
        "observed_text": observed,
        "quality_level": quality_level,
        "areas_present": present,
        "missing_areas": missing,
        "unsupported_assumptions": unsupported,
        "clarification_questions": [QUESTIONS[area] for area in missing],
        "improvement_suggestions": [SUGGESTIONS[area] for area in missing],
        "proposed_improved_note": _improved_note(observed, missing, unsupported),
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
