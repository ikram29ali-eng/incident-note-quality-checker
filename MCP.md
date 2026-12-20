# Local MCP interface

Use the structured incident-handoff tool from a compatible MCP client. The server
reuses `handoff.py` for validation and Markdown rendering. It offers three tools:

| Tool | Result |
| --- | --- |
| `get_handoff_template` | Blank handoff, field labels, allowed states, and limits. |
| `validate_incident_handoff` | Field errors, unknowns, exclusions, partial information, and documentation status. |
| `prepare_incident_handoff` | Validated handoff JSON and Markdown returned to the client. |

`FIELDS_RECORDED` means documentation fields are recorded. It does not verify
facts, approve exclusions, establish operational readiness, or resolve an incident.
Unknown information remains visible in both the structured response and Markdown.

## Install and try

The optional adapter requires **Python 3.11+** and the official MCP Python SDK
**2.4.0**. The existing CLI and desktop form retain their Python 3.10+,
standard-library-only requirements.

From a checkout of this repository:

```sh
python3 -m venv .venv-mcp
.venv-mcp/bin/python -m pip install -r requirements-mcp.txt
.venv-mcp/bin/python mcp_demo.py
```

On Windows, use `.venv-mcp\Scripts\python.exe` instead. The demo starts the server
as a separate process, discovers its tools, validates the blank template, then
prepares the fictional example. It prints JSON containing errors for the blank
form and Markdown/JSON for the completed example, including unknown evidence and
partially unknown impact. It needs no account, model call, token, or API service.
Installation downloads dependencies; the demo itself uses local stdio.

## Connect a client

For clients using an `mcpServers` configuration, replace both example paths with
absolute paths on your machine:

```json
{
  "mcpServers": {
    "incident-handoff": {
      "command": "/absolute/path/to/repo/.venv-mcp/bin/python",
      "args": ["/absolute/path/to/repo/handoff_mcp.py"],
      "env": {"PYTHONDONTWRITEBYTECODE": "1"}
    }
  }
}
```

Configuration formats vary by host. This example describes stdio clients; it is
not a claim that any specific desktop or hosted AI application has been tested.
An actual **Codex CLI 0.179.0** session has been verified separately; see the
[six-step Codex test and recorded tool results](CODEX-TEST.md).
Do not type ordinary text into the server's terminal: stdout carries MCP messages.

To call the tools, get a template and pass its `handoff` object as the `handoff`
argument to validation or preparation. The supplied
[`examples/fictional-handoff.json`](examples/fictional-handoff.json) is a complete
argument value. Each field contains `state`, `value`, `reason`, and `unresolved`
strings. Missing/invalid content produces field errors in validation; preparation
rejects incomplete documentation with an MCP tool error.

## Boundaries

- Stdio only; no HTTP listener, remote authentication, or deployment is included.
- No tool saves files, executes input as code, publishes issues, or accesses an
  incident system. The separate existing GitHub publisher is not exposed.
- Only the nine supported handoff fields and four string properties are accepted.
  Each property is limited to 2,048 characters; serialized handoff JSON is limited
  to 32,768 UTF-8 bytes. These are application checks after protocol parsing, not
  transport-level denial-of-service protection.
- Input text is preserved as data. This is not a prompt-injection filter, secret
  detector, or Markdown sanitizer. A consuming AI host must treat it as untrusted
  content and enforce its own permissions and confirmation rules.
- The adapter does not persist data, but the connected client receives it and may
  retain or send it to a model. Use fictional or sanitized data. Stdout, SDK
  diagnostics, and client logs should be handled accordingly.
- Read-only/idempotency annotations describe behavior; they are not access
  controls. Running stdio locally is not itself an operating-system sandbox.

## Tests

Run the real subprocess protocol tests separately from the dependency-free suite:

```sh
.venv-mcp/bin/python -m unittest discover -s mcp_tests -v
python3 -m unittest discover
python3 test_quality_checker.py
python3 visual_app.py --smoke-test
```

On macOS with `/usr/bin/sandbox-exec`, the same MCP tests can additionally launch
each server with networking and filesystem writes denied:

```sh
HANDOFF_MCP_SANDBOX=1 .venv-mcp/bin/python -m unittest discover -s mcp_tests -v
```

The sandbox profile is a test harness option, not a portable server security
feature. See [verification results](MCP-VERIFICATION.md) for what was actually run.

## Implementation references

- [Official Python SDK v2.4.0](https://github.com/modelcontextprotocol/python-sdk/tree/v2.4.0)
- [MCP security guidance](https://modelcontextprotocol.org/docs/2026-07-28/tutorials/security/security_best_practices)

This adapter was developed with Codex assistance as part of this personal project.
It remains covered by the repository's [MIT License](LICENSE).
