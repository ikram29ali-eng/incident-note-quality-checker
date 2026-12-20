"""Exercise the local handoff server through a real MCP stdio client."""

import asyncio
import json
from pathlib import Path
import sys

from mcp import Client, StdioServerParameters

ROOT = Path(__file__).resolve().parent


async def run():
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(ROOT / "handoff_mcp.py")],
        env={"PYTHONDONTWRITEBYTECODE": "1"},
    )
    async with Client(params, read_timeout_seconds=10) as client:
        tools = (await client.list_tools()).tools
        blank = await client.call_tool("get_handoff_template")
        incomplete = await client.call_tool(
            "validate_incident_handoff", {"handoff": blank.structured_content["handoff"]}
        )
        assert not incomplete.is_error
        assert incomplete.structured_content["documentation_status"] == "INCOMPLETE"
        fictional = json.loads((ROOT / "examples/fictional-handoff.json").read_text())
        prepared = await client.call_tool("prepare_incident_handoff", {"handoff": fictional})
        assert not prepared.is_error
        output = prepared.structured_content
        assert output["handoff"] == fictional
        assert output["validation"]["documentation_status"] == "FIELDS_RECORDED"
        assert output["validation"]["unknown_fields"] == ["evidence"]
        assert output["validation"]["partial_fields"] == ["impact"]
        print(json.dumps({
            "transport": "stdio",
            "client": "official MCP Python SDK",
            "tools": [tool.name for tool in tools],
            "blank_validation": incomplete.structured_content,
            "prepared_handoff": output,
        }, indent=2))


if __name__ == "__main__":
    asyncio.run(run())
