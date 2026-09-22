# Incident Note Quality Checker

An offline, advisory-only Python tool for reviewing fictional or sanitized IT incident notes. It checks whether a note communicates important information clearly and proposes a safer, more complete draft without inventing missing facts.

> **Use fictional or sanitized data only.** Sanitization is an intended-use policy. The checker does not claim to detect every secret, credential, personal detail, or other sensitive item.

## What It Reviews

The checker uses small, explainable rules to review:

- Completeness
- Clarity
- Impact
- Supporting evidence
- Uncertainty and unsupported assumptions
- Escalation status
- Ownership
- Next steps

Its structured result contains:

- Observed text
- Quality level: `GOOD`, `NEEDS_IMPROVEMENT`, or `INSUFFICIENT`
- Areas present
- Missing areas
- Unsupported assumptions
- Clarification questions
- Improvement suggestions
- A proposed improved note

Missing information is shown with visible placeholders such as `[IMPACT NEEDED]`, `[OWNER NEEDED]`, and `[NEXT STEP NEEDED]`. The checker preserves the supplied note and does not fill gaps with invented facts.

## Safety Boundaries

The project is deliberately bounded:

- Operates locally and offline
- Provides advice only
- Uses fictional or sanitized input only
- Does not connect to ServiceNow, employer systems, APIs, production environments, or external networks
- Does not execute commands or take operational action
- Does not submit, update, close, resolve, or escalate incidents
- Does not replace human review or judgment
- Does not claim comprehensive sensitive-data detection

## Requirements

- Python 3 with Tkinter
- No third-party packages

## Command-Line Use

Review one fictional or sanitized note and print structured JSON:

```bash
python3 quality_checker.py "A fictional training service appears unavailable. Impact is not yet known."
```

## Visual Interface

Start the local Tkinter interface:

```bash
python3 visual_app.py
```

The interface provides a large input area, a visible sanitized-data warning, Review Note and Clear buttons, and clearly labeled advisory results.

## Automated Tests

Run the complete fixture-driven test suite:

```bash
python3 test_quality_checker.py
```

The suite covers five fictional cases:

1. A complete, well-written note
2. A vague note missing impact and evidence
3. A note missing ownership and next steps
4. A note presenting an assumption as confirmed fact
5. A nearly empty note

Latest verified result on 2026-09-22: **5/5 PASS**.

The tests verify exact quality classifications and missing areas, clarification behavior, required output sections, fact preservation, visible placeholders, and the absence of claims that the checker accessed ServiceNow, executed commands, or took operational action.

## Project Files

- `quality_checker.py` — explainable review logic and JSON command-line interface
- `visual_app.py` — offline Tkinter interface
- `test_notes.json` — five fictional test fixtures
- `test_quality_checker.py` — fixture-driven automated checks
- `OWNER_EVALUATION.md` — recorded visual evaluation
- `PORTFOLIO_CASE_STUDY.md` — project design and validation case study

## Limitations

- The checker uses deterministic keyword and pattern rules, not full language understanding.
- Results may contain false positives or false negatives when wording differs from expected patterns.
- It cannot establish whether a statement is true or whether evidence is operationally sufficient.
- It cannot guarantee detection or removal of sensitive information.
- It does not store notes, integrate with incident systems, or perform operational work.
- Human review remains required before using any suggested wording.
