"""Check the MCP server through a real MCP client, inside this program."""

import asyncio
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("mcp", reason="needs requirements-mcp.txt")

from mcp import Client  # noqa: E402

import mcp_server  # noqa: E402
from core import data  # noqa: E402
from core.tools import TOOLS, run_tool  # noqa: E402

PROJECT = Path(__file__).resolve().parent.parent


def call(name, **inputs):
    async def go():
        async with Client(mcp_server.server) as client:
            return await client.call_tool(name, inputs)

    return asyncio.run(go())


def test_it_offers_the_same_5_tools_all_marked_read_only():
    async def go():
        async with Client(mcp_server.server) as client:
            return (await client.list_tools()).tools

    tools = asyncio.run(go())
    assert {t.name for t in tools} == set(TOOLS)
    assert all(t.annotations.read_only_hint and t.description for t in tools)


def test_mcp_and_the_app_give_the_same_answer():
    answer = call("get_event_readiness", event="Mumbai").structured_content
    app = run_tool("get_event_readiness", "Partner Forum", "any", "")
    assert (answer["headline"], answer["facts"]) == (app.headline, app.facts)
    assert "Fictional" in answer["note"]


def test_open_items_can_be_filtered_by_city_and_owner():
    answer = call("list_open_items", event="Bengaluru", owner="vikram rao").structured_content
    assert answer["headline"] == "1 item is overdue for Vikram Rao at Leadership Summit"


@pytest.mark.parametrize(
    "tool, inputs, help_text",
    [
        ("get_event_readiness", {"event": "Paris"}, "Partner Forum (Mumbai)"),
        ("get_event_readiness", {"event": "any"}, "Name one event"),
        ("list_open_items", {"owner": "Nobody"}, "Vikram Rao"),
    ],
)
def test_unknown_names_get_help_and_not_a_guess(tool, inputs, help_text):
    result = call(tool, **inputs)
    assert result.is_error and help_text in result.content[0].text


def test_documents_show_their_page_and_unknown_topics_are_not_found():
    found = call("search_documents", question="backup power").structured_content
    assert ", page " in found["facts"][0]
    missing = call("search_documents", question="wifi password").structured_content
    assert missing["headline"] == "Not found in the documents" and not missing["facts"]


def test_a_data_problem_gives_a_clear_message(monkeypatch):
    def broken(*_):
        raise data.DataProblem("events.csv is missing.")

    monkeypatch.setattr(mcp_server, "run_tool", broken)
    result = call("compare_quotations")
    assert result.is_error and "events.csv is missing." in result.content[0].text


def test_a_real_client_can_start_the_server():
    check = subprocess.run(
        [sys.executable, "scripts/check_mcp.py"], cwd=PROJECT,
        capture_output=True, text=True, encoding="utf-8", timeout=150,
    )
    assert check.returncode == 0, check.stdout + check.stderr
    assert "MCP CHECK PASSED" in check.stdout
