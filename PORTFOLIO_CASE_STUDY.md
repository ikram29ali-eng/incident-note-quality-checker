# Portfolio Case Study: Incident Note Quality Checker

## Problem

IT incident notes can become difficult to use when they omit impact, evidence, ownership, escalation status, uncertainty, or next steps. Vague notes can also present assumptions as confirmed facts. The challenge was to build a small portfolio project that highlights these weaknesses without connecting to operational systems or pretending to verify the incident itself.

The intended input is limited to fictional or sanitized notes. The tool is an aid for human review, not an incident-management system.

## Design

The project uses deterministic, explainable text rules rather than an external service or opaque scoring model. One note is reviewed at a time and returned as structured JSON containing:

- Observed text
- Quality level
- Areas present
- Missing areas
- Unsupported assumptions
- Clarification questions
- Improvement suggestions
- A proposed improved note

The proposed note preserves the supplied text. Missing information is represented with visible labels such as `[IMPACT NEEDED]`, `[OWNER NEEDED]`, and `[NEXT STEP NEEDED]` instead of fabricated facts.

A Tkinter interface exposes the same `check_note()` function through a large input field, Review Note and Clear buttons, a prominent sanitized-data warning, and labeled result sections.

## Initial Automated Result: 3/5

The first complete fixture run produced **3/5 PASS**. Two cases failed:

1. A note saying “no owner or follow-up action was recorded” was incorrectly treated as containing next steps because the phrase “follow-up action” matched a positive keyword.
2. The nearly empty note “Issue observed.” was incorrectly treated as containing evidence because of the word “observed,” and uncertainty was treated as present by default.

The failing results were reported without changing the fixtures or weakening the tests.

## Two Corrections

### 1. Negated next-step handling

The next-step logic was updated to distinguish a recorded next step from a negated statement. Phrases where `no` or `without` precede `next step`, `next action`, or `follow-up action` no longer count as present next steps.

This made the checker identify `next_steps` as missing and add `[NEXT STEP NEEDED]` for the documented failure.

### 2. Minimum substance for evidence and uncertainty

Evidence and uncertainty now require a minimally complete note. A two-word statement such as “Issue observed.” no longer receives credit merely because it contains the word “observed” or lacks an explicit unsupported assumption.

This made the checker identify both `evidence` and `uncertainty` as missing and add `[EVIDENCE NEEDED]` and `[UNCERTAINTY NEEDED]`.

## Final Automated Result: 5/5

After the two targeted corrections, all five fixture cases passed:

1. Complete, well-written note — PASS
2. Vague note missing impact and evidence — PASS
3. Note missing ownership and next steps — PASS
4. Assumption presented as confirmed fact — PASS
5. Nearly empty note — PASS

Final verified result on 2026-09-22: **5/5 PASS**.

The automated checks cover exact quality levels and missing-area sets, clarification behavior, required output sections, preservation of supplied facts, visible placeholders, and prohibited operational claims.

## Visual Evaluation

A local Tkinter evaluation used this fictional note:

> The fictional practice portal failed because the latest practice change broke it. Someone is looking into it.

The visual application opened, accepted the note, and displayed `NEEDS_IMPROVEMENT`. It identified unclear wording, missing impact, evidence, uncertainty, escalation, ownership, and next steps. It also flagged the unsupported causal statement.

The proposed improved note preserved the supplied text, used visible placeholders for missing information, and did not invent a cause, owner, impact, evidence, escalation, next action, or other operational fact. The visual evaluation result was **PASS**.

## Safety Boundaries

- Fictional or sanitized input only
- Offline operation
- Advisory output only
- No ServiceNow access
- No employer-system access
- No APIs or external network connections
- No production-environment access
- No command execution by the checker
- No incident submission, update, closure, resolution, or escalation
- No autonomous operational decisions
- No claim of comprehensive secret or sensitive-data detection
- Human judgment remains required

## Technologies

- Python 3
- Python standard library only
- `argparse` and `json` for the command-line interface and structured output
- `re` for bounded, explainable pattern checks
- Tkinter for the local visual interface
- JSON fixtures and a Python test runner for deterministic validation

## Skills Demonstrated

- Translating safety and product requirements into bounded behavior
- Designing explainable text-quality heuristics
- Producing structured JSON output
- Preserving facts while labeling missing information
- Detecting unsupported causal claims
- Building a desktop interface with Tkinter
- Creating fixture-driven regression tests
- Reporting failures before applying targeted corrections
- Performing visual verification and privacy-oriented review
- Maintaining a strict offline and advisory-only scope

## Limitations

- Keyword and regular-expression rules do not provide full semantic understanding.
- Unfamiliar wording may lead to false positives or false negatives.
- The checker cannot determine whether an incident claim is true.
- The checker cannot evaluate the technical quality of underlying evidence.
- The checker does not guarantee detection of secrets, personal data, or confidential information; sanitized input is required by policy.
- The application does not store history, collaborate across users, or integrate with incident-management platforms.
- The five fixtures validate documented scenarios but do not prove correctness for every possible note.
