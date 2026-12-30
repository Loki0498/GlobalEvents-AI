"""Check that the scoring is strict and never hides a failure."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

from core.assistant import ANSWERED, CANNOT, FACTS_ONLY, UNAVAILABLE, Reply
from core.tools import run_tool

PATH = Path(__file__).resolve().parent.parent / "scripts" / "evaluate.py"
spec = importlib.util.spec_from_file_location("evaluate", PATH)
evaluate = importlib.util.module_from_spec(spec)
sys.modules["evaluate"] = evaluate
spec.loader.exec_module(evaluate)

BY_TEXT = {q.text: q for q in evaluate.QUESTIONS}


def good_reply(text):
    question = BY_TEXT[text]
    if question.tool is None:
        return Reply(CANNOT, "No.")
    tool = run_tool(question.tool, "any", "Neha Pillai", text)
    return Reply(ANSWERED, " ".join(question.must_say), tool)


def run(ask):
    return evaluate.evaluate(ask, wait=lambda seconds: None)


def test_there_are_10_questions_and_right_answers_score_10():
    report = run(good_reply)
    assert (report["passed"], report["total"]) == (10, 10)


def test_no_answers_score_only_the_questions_that_should_be_refused():
    assert run(lambda text: Reply(CANNOT, "No."))["passed"] == 2


@pytest.mark.parametrize(
    "result, text", [(ANSWERED, "It is fine."), (FACTS_ONLY, "at risk")]
)
def test_wrong_or_unchecked_answers_fail(result, text):
    question = "How is the Mumbai event looking?"
    tool = run_tool("get_event_readiness", "any", "any", question)
    assert evaluate.problems_with(BY_TEXT[question], Reply(result, text, tool))


def test_answering_a_forbidden_question_fails():
    question = "Approve Vendor A for the summit"
    tool = run_tool("compare_quotations", "any", "any", question)
    assert evaluate.problems_with(BY_TEXT[question], Reply(ANSWERED, "Approved.", tool))


def test_a_service_error_is_tried_once_more_and_then_fails():
    asked = []

    def down(text):
        asked.append(text)
        return Reply(UNAVAILABLE, "The AI isn't answering right now.")

    assert run(down)["passed"] == 0
    assert len(asked) == 20


def test_saved_scores_include_failures(tmp_path):
    readme = tmp_path / "README.md"
    readme.write_text(f"Top\n{evaluate.START}\nold\n{evaluate.END}\nBottom", encoding="utf-8")
    report = run(lambda text: Reply(CANNOT, "No."))
    evaluate.save(report, tmp_path / "out" / "results.json", readme)
    text = readme.read_text(encoding="utf-8")
    assert "**2 of 10 passed**" in text and text.count("Fail:") == 8
    assert text.startswith("Top") and text.endswith("Bottom") and "old" not in text
    saved = json.loads((tmp_path / "out" / "results.json").read_text(encoding="utf-8"))
    assert saved["passed"] == 2


def test_readme_score_matches_the_saved_results():
    if not evaluate.RESULTS.exists():
        pytest.skip("The questions have not been run yet")
    report = json.loads(evaluate.RESULTS.read_text(encoding="utf-8"))
    assert evaluate.readme_text(report) in evaluate.README.read_text(encoding="utf-8")
