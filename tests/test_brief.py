"""Check the brief's first draft, the person's edits and the finished PDF."""

from io import BytesIO

import pytest
from pypdf import PdfReader

from core.brief import Brief, draft, make_pdf, numbers_to_check, problems_with
from core.readiness import all_events

EVENTS = {e["event_id"]: e for e in all_events()}


def text_of(pdf):
    pages = PdfReader(BytesIO(pdf)).pages
    return " ".join(" ".join(page.extract_text() for page in pages).split())


def test_draft_uses_the_event_facts():
    brief = draft(EVENTS["BLR"])
    assert "Leadership Summit is not ready. 2 critical checks have failed" in brief.summary
    assert "Vikram Rao, was due 8 Jan 2027" in brief.next_steps
    assert "permit form" not in brief.next_steps  # That is another event's work.


@pytest.mark.parametrize("event_id", list(EVENTS))
def test_pdf_has_the_facts_for_every_event(event_id):
    event = EVENTS[event_id]
    first = draft(event)
    pdf = make_pdf(event, Brief(first.summary, first.next_steps, "Lokesh"))
    text = text_of(pdf)
    assert pdf.startswith(b"%PDF") and len(PdfReader(BytesIO(pdf)).pages) <= 2
    assert f"{event['name']}: {event['status'].lower()}" in text
    assert "Prepared by Lokesh" in text and "Fictional data" in text
    assert all(check["check_name"] in text for check in event["checks"])


def test_pdf_shows_edits_exactly_as_typed():
    brief = Brief("Budget < ₹5,35,000 & <b>agreed</b>", "Call A&B", "R & D")
    text = text_of(make_pdf(EVENTS["BLR"], brief))
    assert "Budget < INR 5,35,000 & <b>agreed</b>" in text
    assert "Call A&B" in text and "Prepared by R & D" in text


def test_a_changed_number_is_noticed():
    event = EVENTS["BLR"]
    first = draft(event)
    changed = Brief(first.summary.replace("240", "700"), first.next_steps, "Lokesh")
    assert numbers_to_check(event, changed) == ["700"]
    assert "Bengaluru, 240 guests" in text_of(make_pdf(event, changed))


@pytest.mark.parametrize("event_id", list(EVENTS))
def test_the_first_draft_never_gets_a_warning(event_id):
    assert numbers_to_check(EVENTS[event_id], draft(EVENTS[event_id])) == []


def test_missing_or_unsupported_text_is_explained():
    assert problems_with(Brief("Fine", "", "Lokesh")) == []
    assert len(problems_with(Brief(" ", "", " "))) == 2
    assert "can't show" in problems_with(Brief("नमस्ते", "", "Lokesh"))[0]
