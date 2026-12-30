"""Open every page the way a user would, without a browser."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from core import ai, data, guides

GUIDES_TITLE = "Search real fire-safety advice" if guides.ready() else "The guides are not here yet"
APP = str(Path(__file__).resolve().parent.parent / "app.py")


def open_page(name=None):
    app = AppTest.from_file(APP, default_timeout=30).run()
    if name:
        app.switch_page(f"views/{name}.py").run()
    assert not app.exception
    return app


def words(app):
    parts = [*app.title, *app.subheader, *app.markdown, *app.caption, *app.error,
             *app.warning, *app.success]
    return " ".join(str(part.value) for part in parts)


@pytest.mark.parametrize(
    "name, title",
    [(None, "Leadership Summit is not ready"), ("event_readiness", "Leadership Summit is not ready"),
     ("quotations", "Vendor B is the best match at ₹5,35,000"),
     ("documents", "Ask a question, see the source"),
     ("assistant", "Ask about readiness, vendors or open work"),
     ("event_brief", "Brief for Leadership Summit"),
     ("how_it_works", "Rules decide, AI explains"),
     ("guides", GUIDES_TITLE),
     ("open_items", "2 items are overdue")],
)
def test_every_page_opens(name, title):
    app = open_page(name)
    assert app.title[0].value == title
    assert not [e for e in app.error if "went wrong" in e.value]


def test_no_folder_is_named_pages():
    """Streamlit shows raw file names in the menu if a "pages" folder exists."""
    assert not (Path(APP).parent / "pages").exists()


def test_home_shows_what_needs_attention():
    text = words(open_page())
    assert "2 critical checks are overdue" in text
    assert "AV vendor" in text and "Safety plan" in text


def test_home_says_so_when_nothing_is_overdue(monkeypatch):
    load = data.load

    def all_done(table, *args):
        rows = load(table, *args)
        return [{**r, "done": True} for r in rows] if table == "checks" else rows

    monkeypatch.setattr(data, "load", all_done)
    app = open_page()
    assert app.title[0].value == "All events are ready"
    assert "Nothing needs attention today" in words(app)


def test_readiness_changes_with_the_event():
    app = open_page("event_readiness")
    assert "5 of 8 checks have passed" in words(app)
    app.selectbox[0].select("HYD").run()
    assert app.title[0].value == "Founders Evening is on track"
    assert "No checks have failed" in words(app)


def test_vendor_decision_is_checked_then_saved():
    app = open_page("quotations")
    text = words(app)
    assert "Vendor A is ₹45,000 cheaper" in text
    assert "₹75,000 more than Vendor B" in text
    app.button[0].click().run()
    assert "Choose a vendor" in app.error[0].value

    app.selectbox[0].select_index(0)
    app.text_input[0].input("Lokesh")
    app.text_area[0].input("It has backup power")
    app.button[0].click().run()
    assert "Vendor B approved by Lokesh" in app.success[0].value


def ask(app, question):
    app.text_input[0].input(question)
    app.button[0].click().run()
    assert not app.exception
    return app


def test_documents_show_the_answer_and_its_source(fake_gemini):
    fake_gemini.reply = {
        "found": True, "answer": "The advance must not be more than 40%.", "sources": [1],
    }
    app = open_page("documents")
    text = words(ask(app, "How large can the advance payment be?"))
    assert app.title[0].value == "Found in the Vendor policy"
    assert "not be more than 40%" in text and "Vendor policy, page 2" in text
    ask(app, "How large can the advance payment be?")
    assert len(fake_gemini.prompts) == 1  # The saved answer is used again.


def test_documents_work_without_a_key():
    app = ask(open_page("documents"), "What is the hire fee?")
    assert "AI answers are switched off" in words(app)
    assert "Venue agreement, page 1" in words(app)


def test_documents_say_when_nothing_is_found():
    app = open_page("documents")
    example = next(b for b in app.button if "wifi" in b.label)
    example.click().run()
    assert app.title[0].value == "Not found in the documents"


def test_ai_answers_are_limited_for_each_visitor(fake_gemini):
    app = open_page("documents")
    app.session_state["ai_answers_used"] = 20
    ask(app, "What is the hire fee?")
    assert fake_gemini.prompts == []
    assert "Venue agreement, page 1" in words(app)


def test_assistant_shows_the_answer_tool_and_check(fake_gemini):
    fake_gemini.reply = {"answer": "Vendor A has no backup power."}
    app = ask(open_page("assistant"), "Why not choose the cheapest AV vendor?")
    text = words(app)
    assert app.title[0].value == "Vendor B is the best match at ₹5,35,000"
    assert "Vendor A has no backup power" in text and "Every number matches" in text
    assert "Tool used:] Quotations" in text


def test_assistant_shows_no_check_badge_when_nothing_is_found(monkeypatch):
    replies = [{"tool": "search_documents", "event": "any", "owner": "any"},
               {"found": False, "answer": "", "sources": []}]
    monkeypatch.setattr(ai, "api_key", lambda: "not-a-real-key")
    monkeypatch.setattr(ai, "ask_json", lambda *args: replies.pop(0))
    app = ask(open_page("assistant"), "What is the wifi password?")
    assert app.title[0].value == "Not found in the documents"
    assert "Check passed" not in words(app)


def test_assistant_examples_work_without_a_key():
    app = open_page("assistant")
    next(b for b in app.button if "overdue" in b.label).click().run()
    assert app.title[0].value == "2 items are overdue"
    assert "Vikram Rao" in words(app)


def test_brief_needs_a_name_then_makes_a_pdf():
    app = open_page("event_brief")
    app.button[0].click().run()
    assert "Enter your name" in app.error[0].value
    app.text_input[0].input("Lokesh")
    app.button[0].click().run()
    assert "Your PDF is ready" in app.success[0].value
    assert not app.warning
    app.text_area[0].input("The summit is for 700 guests.")
    app.button[0].click().run()
    assert "Not in the event data: 700" in app.warning[0].value
    app.selectbox[0].select("HYD").run()
    assert not app.success  # A PDF for one event is never offered for another.


def test_open_items_can_be_filtered_by_owner():
    app = open_page("open_items")
    assert "Vikram Rao" in words(app)
    app.selectbox[0].select("Farah Khan").run()
    text = words(app)
    assert "Farah Khan" in text and "Vikram Rao" not in text
    assert app.title[0].value == "Nothing is overdue for Farah Khan"


def test_broken_data_shows_a_plain_message(monkeypatch):
    def broken(*args, **kwargs):
        raise data.DataProblem("The file events.csv is missing from the data folder.")

    monkeypatch.setattr(data, "load", broken)
    app = AppTest.from_file(APP, default_timeout=30).run()
    assert not app.exception
    assert "can't load its data" in app.error[0].value
