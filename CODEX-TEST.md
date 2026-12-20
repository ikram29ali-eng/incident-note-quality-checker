# Actual Codex client test

**Result: all six expected outcomes passed on December 20, 2026.**

Codex CLI **0.179.0**, signed in through ChatGPT, connected to the local stdio
adapter and invoked its registered MCP tools. This was an actual AI-agent
session, separate from the Python SDK client tests. The server code tested was
commit `1bc2498f7ba70d6bd90d69967ef0de5521ccaf04`, using Python 3.11.16 and
MCP Python SDK 2.4.0.

| Step | Observed result in Codex's MCP events |
| --- | --- |
| Get template | Returned the nine blank handoff fields. |
| Validate that template | `INCOMPLETE`, with nine field errors. |
| Prepare the fictional example | `FIELDS_RECORDED`; Markdown and structured handoff returned. |
| Validate an earlier next-update time | `INCOMPLETE`: `next_update: must not precede observed_at.` |
| Prepare that invalid handoff | Expected MCP tool error; no structured export returned. |
| Prepare the original valid example again | Succeeded, with output identical to the first valid export. |

The valid responses retained `unknown_fields: ["evidence"]` and
`partial_fields: ["impact"]`, including their explanations in Markdown.
An external check compared the actual arguments with the fictional fixture,
verified the returned values and expected failure, and confirmed six tool calls.
The conclusion does not rely solely on the model's final report.

[Recorded tool requests and responses](mcp_tests/codex-cli-evidence.json) contain
only the relevant MCP events and fictional fixture. Account details, session IDs,
machine paths, unrelated diagnostics, and model usage are not included.

## Scope

The test used a temporary invocation-scoped server configuration and Codex's
read-only sandbox. Saved user MCP settings were not changed. The event log
contained no shell-execution or file-change items and no calls to other MCP
servers. The server was the original adapter, with no mock or alternate server.

This verifies one model-directed workflow in **Codex CLI**, including recovery
after an expected tool error. The Codex desktop GUI, other AI applications,
remote transports, production use, and adversarial behavior were not tested.
Input remained fictional; the adapter still checks documentation rather than
incident truth or operational readiness.
