"""Check the PDFs, the search, and the checks on Gemini's answers."""

import importlib.util
import sys
from pathlib import Path

import pytest

from core import ai
from core.answers import (
    ANSWERED, NOT_FOUND, PASSAGES_ONLY, UNCLEAR, answer_question, unsupported_numbers,
)
from core.data import DataProblem
from core.documents import TITLES, read_passages, search

ROOT = Path(__file__).resolve().parent.parent
POWER = "What do our documents say about backup power?"


def test_every_section_is_read_with_its_page():
    passages = read_passages()
    assert len(passages) == 26
    assert {p.file for p in passages} == set(TITLES)
    assert {p.page for p in passages} == {1, 2}
    assert all(p.text.endswith(".") and "Fictional" not in p.text for p in passages)


def test_saved_pdfs_match_the_script(tmp_path):
    spec = importlib.util.spec_from_file_location("maker", ROOT / "scripts/make_documents.py")
    maker = importlib.util.module_from_spec(spec)
    sys.modules["maker"] = maker
    spec.loader.exec_module(maker)
    maker.make_documents(tmp_path)
    assert read_passages(tmp_path) == read_passages()


def test_missing_pdf_gives_a_clear_message(tmp_path):
    with pytest.raises(DataProblem, match="venue_agreement.pdf"):
        read_passages(tmp_path)


@pytest.mark.parametrize(
    "question, file, section",
    [
        (POWER, "av_requirements.pdf", "Backup power"),
        ("How much is refunded if we cancel?", "venue_agreement.pdf", "Cancellation"),
        ("Who can approve a purchase above INR 6,00,000?", "vendor_policy.pdf", "Approval limits"),
        ("How large can the advance payment be?", "vendor_policy.pdf", "Advance payment"),
        ("Where is the assembly point?", "safety_plan.pdf", "Evacuation"),
        ("When can vendors start setup?", "venue_agreement.pdf", "Hire period"),
        ("Can we use our own caterer?", "venue_agreement.pdf", "Catering"),
        ("How many mics do we need?", "av_requirements.pdf", "Sound"),
    ],
)
def test_search_puts_the_right_passage_in_the_results(question, file, section):
    assert (file, section) in [(p.file, p.section) for p in search(question)]


@pytest.mark.parametrize(
    "question",
    ["What is the wifi password?", "Who is the keynote speaker?", "Is alcohol allowed?",
     "What is the capital of France?", "asdf", "?", ""],
)
def test_search_finds_nothing_when_the_documents_do_not_cover_it(question):
    assert search(question) == []


def test_ai_reads_every_passage_when_the_words_do_not_match(fake_gemini):
    question = "What's the biggest advance we can pay?"
    assert search(question) == []
    sections = [p.section for p in read_passages()]
    fake_gemini.reply = {
        "found": True, "answer": "Up to 40% of the price.",
        "sources": [sections.index("Advance payment") + 1],
    }
    answer = answer_question(question)
    assert answer.result == ANSWERED
    assert [p.section for p in answer.passages] == ["Advance payment"]
    assert all(section in fake_gemini.prompts[0] for section in sections)


@pytest.mark.parametrize(
    "reply",
    [
        {"found": False, "answer": "", "sources": []},
        {"found": True, "answer": "The password is 12345.", "sources": [1]},
        {"found": True, "answer": "Ask at the desk.", "sources": []},
    ],
)
def test_wifi_password_is_never_answered(fake_gemini, reply):
    fake_gemini.reply = reply
    answer = answer_question("What is the wifi password?")
    assert answer.result == NOT_FOUND and not answer.passages


def test_ai_failure_is_not_reported_as_not_found(fake_gemini):
    fake_gemini.reply = ai.AIUnavailable("down")
    answer = answer_question("What is the wifi password?")
    assert answer.result == UNCLEAR and "right now" in answer.text


def test_an_empty_question_never_calls_gemini(fake_gemini):
    assert answer_question(" ").result == NOT_FOUND
    assert fake_gemini.prompts == []


def test_without_a_key_the_passages_still_show():
    answer = answer_question(POWER)
    assert answer.result == PASSAGES_ONLY and answer.passages


def test_good_answer_shows_only_the_passages_it_used(fake_gemini):
    fake_gemini.reply = {
        "found": True, "answer": "The vendor must bring a 20 kVA generator.", "sources": [1],
    }
    answer = answer_question(POWER)
    assert answer.result == ANSWERED
    assert [p.section for p in answer.passages] == ["Backup power"]
    assert POWER in fake_gemini.prompts[0]


@pytest.mark.parametrize(
    "reply",
    [
        {"found": True, "answer": "It runs for 9 hours.", "sources": [1]},   # wrong number
        {"found": True, "answer": "Yes.", "sources": []},                    # no source
        {"found": True, "answer": "Yes.", "sources": [7]},                   # invented source
        {"found": True, "answer": "Yes.", "sources": "1"},                   # wrong type
        {"found": True, "answer": " ", "sources": [1]},                      # empty
        {},
    ],
)
def test_unsupported_answers_are_not_shown(fake_gemini, reply):
    fake_gemini.reply = reply
    answer = answer_question(POWER)
    assert answer.result == PASSAGES_ONLY
    assert "not shown" in answer.text and answer.passages


def test_when_gemini_sees_no_answer_the_app_does_not_claim_there_is_none(fake_gemini):
    fake_gemini.reply = {"found": False, "answer": "", "sources": []}
    answer = answer_question(POWER)
    assert answer.result == UNCLEAR and answer.passages


def test_gemini_failure_still_shows_the_passages(fake_gemini):
    fake_gemini.reply = ai.AIUnavailable("down")
    answer = answer_question(POWER)
    assert answer.result == PASSAGES_ONLY and "right now" in answer.text


def test_numbers_are_compared_in_any_format():
    evidence = "INR 3,20,000 is due at 07:30 on 15 Jan 2027, 80% back."
    assert not unsupported_numbers("320000 by 7:30, 80%.", evidence)
    assert unsupported_numbers("3,20,001", evidence) == {"320001"}
