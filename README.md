# Structured Incident Handoff Assistant

I built this to help write clearer incident handoffs. What do we know, what is
still unknown, and what does the next person need to do?

Fill in the fields, mark each one as known, unknown, or not applicable, then
export the handoff as Markdown or JSON. If part of the impact is known but the
region or duration is not, you can keep both in the same handoff.

It runs locally with Python. No account or AI service is needed for the form.
It is free to use, change, and share under the [MIT license](LICENSE).

![The handoff form filled with fictional data, showing known impact, unknown evidence, and escalation marked not applicable.](docs/images/structured-handoff.png)

*Fictional example. The form records what the writer supplies; it does not verify
incident facts. Please use fictional or sanitized information when testing it.*

## Try the Structured Assistant

Clone the repository first:

```bash
git clone https://github.com/ikram29ali-eng/incident-note-quality-checker.git
cd incident-note-quality-checker
```

Use Python 3.10 or newer. The desktop form needs Tkinter. No third-party Python
packages are required. On systems without Tkinter, use the CLI.

```bash
python3 visual_app.py
python3 handoff.py --input examples/fictional-handoff.json
python3 handoff.py --template > my-handoff.json
```

The form has fields for event, observation time, current status, impact,
evidence, accountable owner, escalation, next action, and next update.

- **Known:** supply a value. Add unresolved details separately for mixed information.
- **Unknown:** explain what is unresolved or unavailable.
- **Not applicable:** explain why that field does not apply.

The form starts without selected states. It checks required values and reasons,
valid timestamp formats with timezones, and that the next update does not precede
the observation. It does not infer facts or verify that a writer selected the
correct state. Not-applicable choices are recorded for human review, not approved
by the software. “Fields recorded” means the form is complete, not that the
incident is ready for handoff or resolved.

Use **Validate and preview**, then **Save handoff JSON** or **Export Markdown**.
Exports include declared unknowns and exclusions. Files stay local unless you
explicitly choose GitHub publication.

Preview a structured handoff as an issue:

```bash
python3 github_issue.py OWNER/REPO --handoff-file examples/fictional-handoff.json --title "Fictional handoff"
```

The optional `--publish` flag uses the existing token and destination-confirmation
flow described below. The structured path bypasses the experimental prose scorer.
No live structured issue publication has been tested.

## Use from an MCP client

An optional local MCP interface lets a compatible client get a blank template,
validate structured handoff fields, and prepare Markdown/JSON. It reuses the same
validation as the form and CLI and returns results without saving files or
publishing issues. It requires Python 3.11+ and the official MCP Python SDK;
the existing form and CLI do not need that dependency.

[Setup and runnable MCP demo](MCP.md) · [Verification and limits](MCP-VERIFICATION.md)
· [Actual Codex CLI test](CODEX-TEST.md)

## Help Test It

I’d like feedback from support engineers and anyone who writes or receives
incident handoffs. Try one fictional example and tell me:

- Is the output useful to the person taking over?
- What is missing or confusing?
- Would you rather use a plain template?

You can [open a feedback issue](https://github.com/ikram29ali-eng/incident-note-quality-checker/issues/new?template=handoff-feedback.md).
Please leave out private incident data and credentials. This is an early version,
and I want to find out whether it helps before adding more to it.

Run checks with:

```bash
python3 -m unittest discover
python3 test_quality_checker.py
python3 visual_app.py --smoke-test
```

The legacy free-text checker remains available via `python3 quality_checker.py`
and `python3 visual_app.py --free-text`. Its evaluation history and known wording
failures appear below; those results do not validate the new structured workflow.
The following sections describe that earlier checker.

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

## Broader Evaluation (Not a Reliability Claim)

The 33 targeted cases from the wider fictional-note evaluation are stored in
`evaluation_regressions.json` and exercised by `test_evaluation_regressions.py`.
Run `python3 -m unittest discover` and `python3 test_quality_checker.py`.
The 33 targeted assertions pass after changes to field recognition, empty-value
handling, clock-time recognition, clause-level causal review, and limited
recognition of superseded impact statements and conflicting owner labels.
`conflicting_areas` reports the detected ownership conflict.

A separate fresh set of 16 fictional notes met 10 targeted expectations and
failed six. Remaining issues include “awaiting assessment” and “not available
yet” unknown wording, “triggered the outage” causal wording, “root cause: not yet
established” being incorrectly flagged, conflicting owners without explicit
handover wording, and “Investigation lead” ownership wording. These failures
were not used to tune the implementation. A fixture regression discovered during
verification was corrected, and rerunning both sets preserved the 33/33 and
10/16 results. Synthetic cases authored by the implementer are not independent
validation or representative accuracy measurements. Human review remains needed.

### Follow-up Evaluation: Six Additional Fixes

The regression corpus now contains 49 cases (the original 33 plus the first
fresh set of 16). All 49 targeted assertions pass. Additional rules recognize
“awaiting assessment,” “not available yet,” “Investigation lead,” and the tested
“triggered the outage/incident” causal wording. “Root cause: not yet established”
is no longer treated as an affirmative causal claim. Differing `Owner:` labels
trigger ownership follow-up without requiring the word “handover.” This is a
conservative conflict heuristic and can flag legitimate transfers.

A second fresh set of 20 fictional notes passed 15 targeted expectations and
failed five. Remaining failures: a completed owner handover is flagged; unknown
duration makes stated impact appear wholly unknown; absent logs override a
supplied trace in the same clause; “Owner: not required” counts as a supplied
owner; and evidence promised for tomorrow counts as already stated evidence.
No implementation changes were made to fit this second fresh set. These results
remain synthetic, author-defined checks rather than independent validation.
No reliability claim follows from the accumulated regression pass rate.

### Mixed Information and Owner Handovers

The regression corpus now includes 69 targeted cases. Known impact with an
unknown duration and supplied trace evidence with unavailable logs retain
`area_status: stated`, while `mixed_areas` and `unknown_details` preserve the
unresolved parts. Mixed areas receive follow-up and `[PARTIALLY UNKNOWN]`
annotations rather than a claim that the whole field is missing. This support
is currently limited to the tested duration and log-availability patterns.
The visual interface and GitHub issue body surface partially unknown areas.
Evidence that “will be collected” is explicitly unknown; `Owner: not required`
is missing ownership. A previous-owner/current-owner sequence with a completed,
valid-time handover is accepted; differing owners without that pattern still
require review. These are documentation heuristics, not factual verification.

All 69 accumulated evaluation assertions, 22 other unit tests, and five fixture
cases pass. Four focused unit tests cover mixed values, future evidence, and
incomplete handovers. A third fresh set met 12/16 targeted expectations. Remaining
failures: unknown affected-user counts are not preserved as mixed details;
measurements “scheduled for tomorrow” count as stated evidence; `Owner: N/A`
counts as stated ownership; and an accepted transfer expressed in prose is
flagged. No implementation changes were made to fit that fresh set. Tests are
synthetic and authored by the implementer, not independent validation.

### Fourth Evaluation Round

The accumulated regression corpus contains 85 targeted cases, all passing.
The latest fixes preserve unknown affected-user/customer counts alongside known
service unavailability, recognize the tested scheduled-evidence wording, reject
`Owner: N/A`, and accept the tested prose transfer only when its target,
accepting team, and final owner match.

A fourth fresh set passed 10/16 targeted expectations. Remaining failures:
“affected-user total is undetermined” is not retained as a mixed detail;
“collection is planned for tomorrow” counts as stated evidence; `Owner: none`
counts as stated ownership; a negated prose transfer is mistakenly accepted;
a legitimate transfer with a period instead of a semicolon is flagged; and
future additional measurements override evidence already supplied in the same
statement. No code was adjusted to fit this fourth set. In particular, the
negated-transfer failure makes the new prose-transfer heuristic unsuitable as
an authoritative ownership check. Human review is required. The fresh sets
are synthetic, implementer-authored evaluations, not independent validation.

### Clause and Transition Parsing

Evidence availability is now evaluated per assertion clause, rather than using
the last matching sentence for the whole evidence area. Available observations
and planned or unavailable sources are aggregated separately: stated evidence
is preserved alongside `unknown_details` and `mixed_areas`. Negation of an
incident event does not itself negate evidence recording that event.

Ownership review now walks adjacent owner declarations and checks intervening
completed handover events. A prose transfer must name the final owner, precede
that team's affirmative acceptance, and contain a valid clock time. Negated
transfer or acceptance clauses cannot resolve a conflict. A completed transition
does not excuse a later unresolved owner change. The supported structured
previous-owner/current-owner pattern remains available. These are constrained
text rules, not a general natural-language parser or factual verification.

All 101 accumulated evaluation assertions pass. Four focused parsing tests
exercise evidence ordering, negation scope, and multiple ownership transitions.
A fifth fresh set passes 13/16 targeted expectations. Remaining failures: “log
S5 will show recorded failures after collection tomorrow” counts as available
evidence; an unknown affected region is not retained as mixed impact; and
`Owner: -` counts as stated ownership. No changes were made to fit this fresh
set. Synthetic implementer-authored evaluation does not establish reliability.

### Sixth Evaluation Round

The accumulated corpus now contains 117 targeted evaluation assertions, all
passing. Future evidence verbs (`will show`, `will record`, `will confirm`,
`will contain`) take precedence over past-looking words in the same clause.
Unknown affected-region details are retained alongside stated impact. An ASCII
hyphen alone in an owner field is missing ownership. Three focused unit tests
also exercise these cases and their follow-up output.

The sixth fresh fictional-note evaluation passed 12/16 targeted expectations.
Remaining failures: conditional evidence (“would show”), future verbs separated
by an adverb (“will eventually show”), unknown affected-location wording, and an
em dash owner placeholder. No implementation changes were made to fit this
fresh set. These synthetic cases are authored by the implementer and are not
independent validation or a representative accuracy estimate.
