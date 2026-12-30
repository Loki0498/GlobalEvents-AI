"""Open every page the way a user would, without a browser."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from core import data

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def open_page(name=None):
    app = AppTest.from_file(APP, default_timeout=30).run()
    if name:
        app.switch_page(f"pages/{name}.py").run()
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
     ("open_items", "2 items are overdue")],
)
def test_every_page_opens(name, title):
    app = open_page(name)
    assert app.title[0].value == title
    assert not [e for e in app.error if "went wrong" in e.value]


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
    assert app.title[0].value == "Founders Evening is ready"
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
