# Incident Note Quality Checker

A Python tool with offline, advisory-only review and optional GitHub issue publication for reviewing fictional or sanitized IT incident notes. It checks whether a note communicates important information clearly and proposes a safer, more complete draft without inventing missing facts.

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

- Note review operates locally and offline; the optional publishing command connects to GitHub only after confirmation
- Provides advice only
- Uses fictional or sanitized input only
- Does not connect to ServiceNow or employer systems; the optional publishing command uses the GitHub REST API
- Does not execute remediation commands; optional publication creates a GitHub issue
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
- Offline review does not store notes or integrate with incident systems. Publishing sends the displayed note and review to GitHub and stores them there as an issue.
- Human review remains required before using any suggested wording.

## Optional GitHub Issue Creation

The separate `github_issue.py` command turns a note review into an issue draft.
The original review CLI and Tkinter interface remain offline. This feature is
currently available through the command line only.

Save a fictional or sanitized note in a UTF-8 file, then preview:

```bash
python3 github_issue.py OWNER/REPO --note-file sanitized-note.txt --title "Incident note review"
```

To publish, set `GITHUB_TOKEN` securely in your local environment, then run:

```bash
python3 github_issue.py OWNER/REPO --note-file sanitized-note.txt --title "Incident note review" --publish
```

Use a fine-grained token restricted to the destination repository with **Issues:
write** permission. Do not put the token in source files, command arguments, or
commits. The command shows the exact destination, title, and body, then asks you
to type `OWNER/REPO` to confirm publication. Ensure the content is sanitized;
anyone with access to the repository may be able to read it. The tool does not
redact sensitive information automatically.

A successful response prints the created issue URL. Authentication, access,
validation, and network errors produce a failure exit code. Requests time out
after 20 seconds and are never automatically retried. If creation cannot be
confirmed, check GitHub before retrying because the issue may already exist.
Credentials are sent only to `api.github.com`; redirects are rejected.

Run integration contract tests without credentials or network requests:

```bash
python3 -m unittest -v test_github_issue
python3 test_quality_checker.py
```

The integration tests cover payload generation, destination validation, HTTP
request details, error handling, preview, cancellation, and explicit confirmation.
They mock GitHub responses and do not establish live authentication or creation.

API reference: https://docs.github.com/en/rest/issues/issues#create-an-issue

## Verified Live GitHub Test

On **2026-12-20 (UTC)**, the actual `github_issue.py --publish` command
successfully created [issue #1 — Fictional integration test](https://github.com/ikram29ali-eng/incident-note-quality-checker/issues/1)
in this repository using a fictional training-dashboard note. The command
previewed the payload, received the destination-name confirmation, authenticated
to GitHub, and returned the created issue URL.

An independent read of the issue verified its title, fictional note, generated
review, and author (`ikram29ali-eng`). The checker classified the note as `GOOD`
and generated no clarification questions. No real incident data was used.

This verifies one live success path: authenticated issue creation and subsequent
retrieval. It does not establish production readiness or live coverage of error
conditions. The separate automated checks passed **5/5 note-review fixtures**
and **7/7 integration tests**; the integration tests use mocked GitHub responses.

### Live Test of Explicitly Unknown Information

On **2026-12-20 (UTC)**, the updated `github_issue.py --publish` command
successfully created [issue #2 — Explicitly unknown incident information](https://github.com/ikram29ali-eng/incident-note-quality-checker/issues/2).
The fictional note included an event, observation time, and current status,
followed by “Impact unknown. No logs available. Owner: unassigned. Escalation
not recorded. Next step: undecided.” No real incident data was used.

Before publication, the local result was checked for:

- Quality level `NEEDS_IMPROVEMENT`.
- Five `explicitly_unknown` areas: impact, evidence, escalation, ownership,
  and next steps.
- An empty `missing_areas` list: these areas were explicitly acknowledged as
  unknown rather than omitted.
- Five `[EXPLICITLY UNKNOWN]` annotations in the generated issue body.

After publication, an independent GitHub read confirmed that the issue title
and body exactly matched the locally generated payload, including the unknown
area list, preserved fictional note, annotations, and clarification questions.
The issue author was verified as `ikram29ali-eng`.

This test verifies the updated unknown-information handling through live issue
creation and retrieval. It does not establish classification accuracy for
other wording or live coverage of failure conditions. Issue #1 above records
the earlier implementation's behavior before the stricter review rules.

## Existing Tools and Project Scope

Creating GitHub issues programmatically is an established capability:

- [GitHub CLI's `gh issue create`](https://cli.github.com/manual/gh_issue_create)
  creates issues and accepts their body from a file with `--body-file`.
- [incident.io's GitHub integration](https://incident.io/integrations)
  exports incident follow-ups as GitHub Issues and synchronizes changes.

This project makes no claim to have invented issue creation or incident-to-issue
workflows. Its scope is a small Python implementation combining explainable
incident-note quality checks, visibly marked missing information, and optional
GitHub publication after preview and explicit confirmation. It does not provide
the incident-management and synchronization features of those broader tools.
If creating an issue from an existing text file is all you need, GitHub CLI
already supports that task.

## Information Status and Follow-up

Each review now includes `area_status`, mapping each review area to `missing`,
`explicitly_unknown`, or `stated`. These describe the wording detected in the
note; `stated` does not mean verified or factually correct. `unknown_areas` lists
explicit unknowns separately from `missing_areas`. `follow_up_areas` includes
both, plus next steps without a detected update point. The visual interface and
GitHub issue body also show explicitly unknown information.

For example, “No logs available” is explicitly unknown evidence, and “Owner:
unassigned” is explicitly unknown ownership. Neither is credited as a supplied
value. An empty `Owner:` label is missing. Explicit unknowns generate follow-up
questions and `[EXPLICITLY UNKNOWN]` draft annotations. Under this conservative
policy, unresolved unknowns prevent a `GOOD` rating, even when acknowledging them
is appropriate documentation practice.

Completeness now requires detected event wording, an observation time, and a
current status. `missing_details` identifies absent basic details. Next steps
also need a detected update point. Unqualified `Root cause:` and `Root cause is`
claims are flagged for review. Qualifier matching uses word boundaries.

The original fixture expectations were revised for the stricter contract:
the complete narrative still has an unconfirmed trigger requiring follow-up;
the vague and unsupported-claim examples lack basic details; and “no owner” is
now explicitly unknown rather than missing. These are intentional changes to
classification, not evidence of improved accuracy on unseen incident notes.

Run the added regression suite with:

```bash
python3 -m unittest -v test_information_status test_github_issue
python3 test_quality_checker.py
```

The rules remain bounded text heuristics. They do not validate timestamps,
prove evidence, resolve contradictions, or understand every phrasing. The new
regressions cover documented examples; broader accuracy remains unmeasured.
