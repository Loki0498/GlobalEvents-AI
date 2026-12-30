"""Check the 5 tools and the assistant's safety checks, with a fake Gemini."""

from pathlib import Path

import pytest

from core import ai, data
from core.assistant import ANSWERED, CANNOT, EXAMPLES, FACTS_ONLY, UNAVAILABLE, ask
from core.tools import TOOLS, run_tool

READY_QUESTION = "Why is the Bengaluru summit not ready?"


@pytest.fixture
def script(monkeypatch):
    """Give Gemini a list of replies, used in order."""

    def use(*replies):
        waiting, prompts = list(replies), []

        def fake(instructions, prompt, schema):
            prompts.append(prompt)
            reply = waiting.pop(0)
            if isinstance(reply, Exception):
                raise reply
            return reply

        monkeypatch.setattr(ai, "api_key", lambda: "not-a-real-key")
        monkeypatch.setattr(ai, "ask_json", fake)
        return prompts

    return use


def choice(tool, event="any", owner="any"):
    return {"tool": tool, "event": event, "owner": owner}


def test_there_are_exactly_the_5_agreed_tools():
    assert set(TOOLS) == {
        "get_programme_summary", "get_event_readiness", "compare_quotations",
        "search_documents", "list_open_items",
    }


def test_tools_never_change_the_data_files():
    folder = data.DATA_FOLDER
    before = {p: p.read_bytes() for p in Path(folder).rglob("*") if p.is_file()}
    for name in TOOLS:
        run_tool(name, "Leadership Summit", "Vikram Rao", "backup power")
    assert before == {p: p.read_bytes() for p in Path(folder).rglob("*") if p.is_file()}


@pytest.mark.parametrize(
    "name, event, owner, headline",
    [
        ("get_programme_summary", "any", "any", "Leadership Summit is not ready"),
        ("get_event_readiness", "Partner Forum", "any", "Partner Forum is at risk"),
        ("get_event_readiness", "Made up event", "any", "Leadership Summit is not ready"),
        ("compare_quotations", "any", "any", "Vendor B is the best match at ₹5,35,000"),
        ("list_open_items", "any", "any", "2 items are overdue"),
        ("list_open_items", "any", "Vikram Rao", "1 item is overdue for Vikram Rao"),
        ("list_open_items", "Founders Evening", "any", "Nothing is overdue at Founders Evening"),
    ],
)
def test_python_writes_the_headline(name, event, owner, headline):
    assert run_tool(name, event, owner, "").headline == headline


def test_every_example_works_without_the_ai():
    for question in EXAMPLES:
        reply = ask(question)
        assert reply.result == FACTS_ONLY and reply.tool.facts


def test_other_questions_need_the_ai():
    assert ask("Who leads the Mumbai event?").result == UNAVAILABLE


def test_ai_chooses_a_tool_then_explains_its_facts(script):
    prompts = script(
        choice("get_event_readiness", "Partner Forum"),
        {"answer": "Partner Forum is at risk because permits are due 14 Jan 2027."},
    )
    reply = ask("How is Mumbai looking?")
    assert reply.result == ANSWERED
    assert reply.tool.headline == "Partner Forum is at risk"
    assert "Submit the event permit form" in prompts[1]


def test_heading_is_about_the_event_in_the_question(script):
    script(choice("get_programme_summary"), {"answer": "Partner Forum is at risk."})
    assert ask("HOW IS THE MUMBAI EVENT LOOKING?").tool.headline == "Partner Forum is at risk"


def test_questions_about_two_events_keep_the_summary(script):
    script(choice("get_programme_summary"), {"answer": "Hyderabad is ready."})
    reply = ask("Is Mumbai or Hyderabad in better shape?")
    assert reply.tool.tool == "get_programme_summary"


@pytest.mark.parametrize(
    "event, reason",
    [("Leadership Summit", "2 critical checks have failed: AV vendor, Safety plan"),
     ("Partner Forum", "1 check is due within 7 days: Permits"),
     ("Founders Evening", "No check has failed")],
)
def test_python_gives_the_reason_for_each_status(event, reason):
    assert any(reason in fact for fact in run_tool("get_event_readiness", event, "any", "").facts)


@pytest.mark.parametrize("tool", ["none", "delete_everything", None])
def test_only_the_5_tools_can_run(script, tool):
    script(choice(tool))
    reply = ask("Approve Vendor A")
    assert reply.result == CANNOT and reply.tool is None


def test_answer_with_an_unknown_number_is_not_shown(script):
    script({"answer": "7 checks failed."})
    reply = ask(READY_QUESTION)
    assert reply.result == FACTS_ONLY and "7 checks" not in reply.text
    assert reply.tool.headline == "Leadership Summit is not ready"


def test_ai_failure_still_shows_the_facts(script):
    script(ai.AIUnavailable("down"))
    assert ask(READY_QUESTION).result == FACTS_ONLY
    script(ai.AIUnavailable("down"))
    assert ask("How is Mumbai looking?").result == UNAVAILABLE


def test_document_questions_show_the_passage(script):
    script({"found": True, "answer": "No more than 40% of the price.", "sources": [1]})
    reply = ask("How large can an advance payment be?")
    assert reply.result == ANSWERED
    assert [p.section for p in reply.tool.passages] == ["Advance payment"]


def test_open_items_name_the_city_so_city_questions_can_be_answered():
    facts = run_tool("list_open_items", "Partner Forum", "any", "When is the Mumbai permit due?").facts
    permit = next(f for f in facts if "permit" in f)
    assert "Mumbai" in permit and "14 Jan 2027" in permit
