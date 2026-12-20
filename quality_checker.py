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
    """Flag affirmative causal claims unless their own clause is qualified."""
    findings = []
    for sentence in re.split(r"(?<=[.!?])\s+", note):
        for clause in sentence.split(";"):
            text = clause.lower()
            causal = re.search(r"\b(?:because|caused by|due to|resulted from|triggered (?:the |an )?(?:outage|incident|failure)|root cause\s*(?::|is)|broke it|confirmed that)\b|\broot cause\s*:", text)
            if not causal:
                continue
            if re.search(r"\b(?:not|never)\s+(?:caused by|due to)|\b(?:did not|didn't) cause", text):
                continue
            if re.search(r"\broot cause\s*:\s*not (?:yet )?established\b", text):
                continue
            # A negated verification claim supplies no support.
            unverified = bool(re.search(r"\b(?:not|never)\s+(?:verified|confirmed)", text))
            qualified = bool(re.search(r"\b(?:may|might|possibly|suspect(?:ed)?|appears|seems|unconfirmed|unknown|investigating|verified)\b|\b(?:evidence shows|log confirms)\b", text))
            if unverified or not qualified:
                findings.append(sentence.strip())
                break
    return findings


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


def _valid_time(text: str) -> bool:
    return bool(re.search(r"\b(?:[01]?\d|2[0-3]):[0-5]\d\b|\b(?:today|yesterday|tomorrow)\b|\b\d{4}-\d{2}-\d{2}\b|\bin \d+ minutes?\b|\b(?:half past|quarter past|quarter to) \w+|\bbefore the next\b", text))


def _clauses(note: str) -> list[str]:
    """Separate assertion clauses before interpreting negation or availability."""
    return [part.strip().lower() for part in re.split(r"[.!?;\n]+|,?\s+but\s+", note) if part.strip()]


def _negated(text: str) -> bool:
    return bool(re.search(r"\b(?:no|not|never|neither|without)\b|\b(?:didn't|hasn't|wasn't|isn't)\b", text))


def _evidence_assertions(note: str) -> tuple[str | None, list[str]]:
    available, unresolved = [], []
    for clause in _clauses(note):
        if not re.search(r"\b(?:evidence|logs?|traces?|measurements?|screenshots?|collection)\b", clause):
            continue
        if re.search(r"\b(?:next steps?|next action|will (?:review|inspect|compare|examine))\b", clause):
            continue
        pending = bool(re.search(r"\b(?:planned|scheduled|pending|unknown|unavailable|will (?:be|show|record|confirm|contain)|to be collected|not available|not been collected)\b", clause))
        supplied = bool(re.search(r"\b(?:shows?|recorded|confirms?|contains?|observed)\b", clause))
        absent = bool(re.search(r"\bno (?:supporting )?(?:logs?|evidence|traces?|measurements?)\b|\b(?:does not|did not|never) (?:show|record|confirm|contain)\b", clause))
        if pending or absent:
            unresolved.append(clause)
        elif supplied:
            available.append(clause)
    if available:
        return "stated", unresolved
    if unresolved:
        return "explicitly_unknown", unresolved
    return None, []


def _owner_conflicts(note: str) -> list[str]:
    """Resolve adjacent owner transitions using intervening affirmative events."""
    clauses = _clauses(note)
    declarations = []
    for index, clause in enumerate(clauses):
        match = re.fullmatch(r"(?:(?:previous|current) )?owner\s*:\s*(.+)", clause)
        if match:
            declarations.append((index, match.group(1).strip()))
    for (before, old), (after, new) in zip(declarations, declarations[1:]):
        if old == new:
            continue
        events = clauses[before + 1:after]
        structured = (clauses[before].startswith("previous owner:")
                      and clauses[after].startswith("current owner:"))
        completed = any(re.fullmatch(r"handover completed at (?:[01]?\d|2[0-3]):[0-5]\d(?: utc)?", event) for event in events)
        target_seen, accepted = False, False
        for event in events:
            if _negated(event):
                continue
            transfer = re.fullmatch(r"ownership transferred to (.+?) at (?:[01]?\d|2[0-3]):[0-5]\d(?: utc)?", event)
            if transfer:
                target_seen = transfer.group(1).strip() == new
                accepted = False
            elif target_seen and event == new + " accepted":
                accepted = True
        if not ((structured and completed) or (target_seen and accepted)):
            return ["ownership"]
    return []


def _information_status(note: str, detected: dict[str, bool]) -> tuple[dict[str, str], list[str]]:
    """Classify field wording; supplied values are not independently verified."""
    lower = note.lower()
    statuses = {area: "stated" if detected[area] else "missing" for area in AREA_ORDER}
    labels = {
        "impact": r"impact",
        "evidence": r"evidence|logs?|traces?|measurements?",
        "ownership": r"owner(?:ship)?|assigned|responsible|investigation lead",
        "escalation": r"escalation|escalated|support lead notified",
        "next_steps": r"next steps?|next action|will (?:review|examine|compare|inspect)",
    }
    unknown = r"\b(?:unknown|unassigned|undecided|unavailable|pending|undetermined|awaiting assessment|not (?:yet )?(?:known|collected|assigned|decided|recorded|available)|has not been (?:collected|assigned)|have not decided|no (?:supporting )?(?:logs?|evidence|owner))\b"
    segments = re.split(r"[.!?\n]+", lower)
    for area, label in labels.items():
        matches = [part.strip() for part in segments if re.search(r"\b(?:"+label+r")\b", part)]
        if area == "evidence":
            matches = [part for part in matches if not re.search(r"\b(?:next steps?|next action|will (?:review|examine|compare|inspect))\b", part)]
        if not matches:
            continue
        # Later explicit statements supersede older statements in this heuristic.
        part = matches[-1]
        if area == "impact" and "now confirmed" in part:
            statuses[area] = "stated"
        elif area == "ownership" and re.search(r"(?:owner|investigation lead)\s*:\s*(?:(?:not required|n/a|none)\b|-\s*$)", part):
            statuses[area] = "missing"
        elif area == "evidence" and re.search(r"\b(?:will be|to be) collected\b|\b(?:are|is) scheduled for (?:tomorrow|later|next|\d)", part):
            statuses[area] = "explicitly_unknown"
        elif area == "impact" and re.search(r"\b(?:users?|sessions?|customers?)\b.*\b(?:unable|affected|could not)\b|\b\d+ affected users?\b|\b(?:loading|service|dashboard|portal) unavailable\b", part):
            statuses[area] = "stated"
        elif area == "evidence" and re.search(r"\b(?:trace|log|screenshot|measurement)\s+\w+\s+(?:shows?|recorded|confirms?)\b", part):
            statuses[area] = "stated"
        elif re.search(unknown, part):
            statuses[area] = "explicitly_unknown"
        elif re.search(r"(?:"+label+r")\s*:\s*$", part):
            statuses[area] = "missing"
        elif area == "next_steps":
            value = re.sub(r"^(?:next steps?|next action)\s*:\s*", "", part)
            statuses[area] = "stated" if re.search(r"\b(?:review|examine|compare|inspect|document|provide|update|report|check|investigate|monitor|retry|contact|restore|retest)\b", value) else "missing"
        else:
            statuses[area] = "stated"
    evidence_status, _ = _evidence_assertions(note)
    if evidence_status is not None:
        statuses["evidence"] = evidence_status
    if re.search(r"\b(?:cause|trigger)\s*(?:is |:)?\s*(?:not (?:yet )?confirmed|unknown|unconfirmed)\b", lower):
        statuses["uncertainty"] = "explicitly_unknown"
    timing = _valid_time(re.split(r"\bnext steps?\b|\bnext action\b", lower)[0])
    event = bool(re.search(r"\b(?:failed|failure|errors?|503|unavailable|slow|could not|unable to|returning)\b", lower))
    current = bool(re.search(r"\b(?:current status|status)\s*:\s*\w+|\b(?:remains?|remained|still|resolved|restored|investigating|ongoing)\b", lower))
    if re.search(r"current status\s*:\s*(?:[.!?]|$)|current state has not been established", lower):
        current = False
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
    if unsupported and statuses["evidence"] == "stated":
        statuses["evidence"] = "missing"
    present = [area for area in AREA_ORDER if statuses[area] == "stated"]
    missing = [area for area in AREA_ORDER if statuses[area] == "missing"]
    unknown = [area for area in AREA_ORDER if statuses[area] == "explicitly_unknown"]
    unknown_details = {area: [] for area in AREA_ORDER}
    for clause in re.split(r"[.!?;\n]+", observed.lower()):
        if re.search(r"\bduration\s+(?:is )?unknown\b|\b(?:number|count) of affected (?:users|sessions|customers) (?:is )?unknown\b", clause):
            unknown_details["impact"].append(clause.strip())
        if re.search(r"\bno logs? available\b", clause):
            unknown_details["evidence"].append(clause.strip())
    for clause in _clauses(observed):
        if re.search(r"\b(?:affected[- ]user total|affected (?:user|customer|session) count|affected regions?)\b.*\b(?:unknown|undetermined)\b", clause):
            unknown_details["impact"].append(clause)
    _, evidence_unknowns = _evidence_assertions(observed)
    unknown_details["evidence"] = evidence_unknowns
    mixed = [area for area in AREA_ORDER if statuses[area] == "stated" and unknown_details[area]]
    follow_up = list(dict.fromkeys(missing + unknown + mixed))
    # A next action without an update point is documented but incomplete.
    action_parts = re.split(r"next steps?\s*:|next action\s*:|will (?:review|examine|compare|inspect)", observed.lower())
    update_point = len(action_parts) > 1 and _valid_time(action_parts[-1])
    if statuses["next_steps"] == "stated" and not update_point:
        follow_up = list(dict.fromkeys(follow_up + ["next_steps"]))

    conflicts = _owner_conflicts(observed)
    follow_up = list(dict.fromkeys(follow_up + conflicts))
    word_count = len(re.findall(r"\b[\w'-]+\b", observed))
    if word_count < 3:
        quality_level = "INSUFFICIENT"
    elif not follow_up and not unsupported and not conflicts:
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
        "conflicting_areas": conflicts,
        "mixed_areas": mixed,
        "unknown_details": unknown_details,
        "missing_details": missing_details,
        "follow_up_areas": follow_up,
        "unsupported_assumptions": unsupported,
        "clarification_questions": [QUESTIONS[area] for area in follow_up],
        "improvement_suggestions": [SUGGESTIONS[area] for area in follow_up],
        "proposed_improved_note": _improved_note(observed, [area for area in follow_up if area not in mixed], unsupported, unknown)
        + "".join(f"\n[PARTIALLY UNKNOWN] {area}: {'; '.join(unknown_details[area])}" for area in mixed),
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
