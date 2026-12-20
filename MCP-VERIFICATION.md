# MCP verification — December 20, 2026

The local adapter was tested with the official MCP Python SDK **2.4.0** on macOS
x86_64, Python **3.11.16** and **3.13.3**. These are local results, not hosted CI or independent
review. Fictional examples were used throughout.

| Check | Observed result |
| --- | --- |
| Real MCP stdio subprocess suite | **10/10 tests passed**. |
| Actual Codex CLI 0.179.0 session | **6/6 expected outcomes verified** from recorded MCP requests and responses; see [Codex test](CODEX-TEST.md). |
| Fresh Python 3.13.3 virtual environment, documented pip installation | Installation succeeded; **10/10 protocol tests passed** and the demo passed again. |
| Same suite with networking and filesystem writes denied for each server | **10/10 tests passed** using macOS `sandbox-exec`. |
| Standalone sandbox probe | A loopback connection attempt and filesystem write both failed with permission errors. |
| `mcp_demo.py` | Discovered all three tools, rejected the blank template as incomplete, and prepared the fictional handoff with unknown evidence and partially unknown impact retained. |
| Existing dependency-free unit suite | **39/39 tests passed**, including its existing evaluation assertions. |
| Legacy note-review fixtures | **5/5 passed**. |
| Existing desktop smoke test | `WINDOW_READY mapped=1 viewable=1`. |

The sandboxed run used Python 3.11.16. The existing application checks used
Python 3.13.3 without the optional MCP dependency installed. The clean pip install
built a transitive dependency from source; platforms without prebuilt wheels may
need build tools. The virtual environments and installed dependencies are local
test assets and are not committed.

The protocol tests check tool discovery and schemas; blank-template behavior;
Markdown/JSON output compared with the core module; declared unknowns, exclusions,
and mixed information; invalid states and timestamps; malformed structures;
character and aggregate UTF-8 limits; missing arguments; and recovery after
rejected requests. An instruction-like field remains literal text and creates
no file in the server's temporary working directory. An unregistered publication
tool is rejected.

## What these results establish

The SDK client and separately launched adapter exchange real MCP messages over
stdio. Existing handoff validation and export behavior are available through the
three tools. The tested server also operates under an OS policy denying network
access and filesystem writes.

## Limits

- Model-directed tool use was verified in Codex CLI. No desktop GUI client,
  browser client, remote HTTP transport, OAuth flow, or live incident system was tested.
- The sandbox is an optional macOS test condition, not an installed runtime
  restriction or a claim of comprehensive isolation.
- These checks do not establish incident truth, usability, production readiness,
  prompt-injection resistance, sensitive-data detection, or load-test capacity.
- Application input limits act after the SDK parses a protocol message.
- The core validator and renderer were reused without modification. The legacy
  prose checker's documented limitations remain separate from this adapter.

See [MCP.md](MCP.md) for installation, client configuration, and exact test commands.
