"""Start the MCP server the way an AI app does, and use all 5 tools.

It needs no key and no internet. Run it with: python scripts/check_mcp.py
"""

import asyncio
import sys
import tempfile
from pathlib import Path

try:
    from mcp import Client, StdioServerParameters
except ImportError:
    sys.exit("Install the MCP package first: python -m pip install -r requirements-mcp.txt")

SERVER = Path(__file__).resolve().parent.parent / "mcp_server.py"
CALLS = [
    ("get_programme_summary", {}, "Leadership Summit is not ready"),
    ("get_event_readiness", {"event": "Mumbai"}, "Partner Forum is at risk"),
    ("compare_quotations", {}, "Vendor B is the best match at ₹5,35,000"),
    ("search_documents", {"question": "backup power"}, "Found in the documents"),
    ("list_open_items", {}, "2 items are overdue"),
]


async def check() -> int:
    failed = 0
    # Start it from another folder, because AI apps do that too.
    server = StdioServerParameters(
        command=sys.executable, args=[str(SERVER)], cwd=tempfile.gettempdir()
    )
    async with Client(server, read_timeout_seconds=60) as client:
        tools = (await client.list_tools()).tools
        print(f"Connected. The server offers {len(tools)} tools.\n")
        for name, inputs, expected in CALLS:
            result = await client.call_tool(name, inputs)
            answer = (result.structured_content or {}).get("headline", "No answer")
            passed = answer == expected
            failed += not passed
            print(f"{'PASS' if passed else 'FAIL'}  {name}: {answer}")
    return failed


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        problems = asyncio.run(asyncio.wait_for(check(), timeout=120))
    except Exception as problem:
        sys.exit(f"\nMCP CHECK FAILED: the server did not start ({type(problem).__name__}).")
    if problems:
        sys.exit("\nMCP CHECK FAILED")
    print("\nMCP CHECK PASSED")
