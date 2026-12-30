"""Check the rules in CLAUDE.md: formats, readiness, quotations, open items and data."""

from datetime import date, timedelta

import pytest

from core import data
from core.data import DataProblem
from core.formatting import count, day, money
from core.open_items import list_open_items
from core.quotations import compare, decision_problems
from core.readiness import (
    ALL_CHECKS, AT_RISK, CRITICAL_CHECKS, DUE, FAILED, NOT_READY, ON_TRACK, PASSED, READY,
    all_events, assess, check_result, headline,
)

TODAY = date(2027, 1, 11)
EVENT = {"event_id": "X", "name": "Test event", "event_date": date(2027, 2, 1)}


def make_checks(**changes):
    """Eight finished checks. Pass a due date to make one unfinished."""
    rows = []
    for name in sorted(ALL_CHECKS):
        due = changes.get(name.replace(" ", "_"))
        rows.append({"check_name": name, "done": due is None, "due_date": due or TODAY})
    return rows


@pytest.mark.parametrize(
    "amount, expected",
    [(0, "₹0"), (999, "₹999"), (1000, "₹1,000"), (535000, "₹5,35,000"),
     (12345678, "₹1,23,45,678"), (-45000, "-₹45,000")],
)
def test_money_uses_indian_format(amount, expected):
    assert money(amount) == expected


def test_day_and_count():
    assert day(date(2027, 3, 5)) == "5 Mar 2027"
    assert (count(1, "check"), count(2, "check")) == ("1 check", "2 checks")


def test_check_result_changes_the_day_after_the_due_date():
    assert check_result(True, TODAY - timedelta(days=30), TODAY) == PASSED
    assert check_result(False, TODAY, TODAY) == DUE
    assert check_result(False, TODAY - timedelta(days=1), TODAY) == FAILED


def test_all_checks_done_is_ready():
    assert assess(EVENT, make_checks(), TODAY)["status"] == READY


@pytest.mark.parametrize("name", sorted(CRITICAL_CHECKS))
def test_any_failed_critical_check_blocks_the_event(name):
    late = {name.replace(" ", "_"): TODAY - timedelta(days=1)}
    assert assess(EVENT, make_checks(**late), TODAY)["status"] == NOT_READY


def test_failed_check_that_is_not_critical_is_a_risk():
    checks = make_checks(Catering=TODAY - timedelta(days=1))
    assert assess(EVENT, checks, TODAY)["status"] == AT_RISK


def test_due_soon_ends_after_7_days():
    soon = make_checks(Permits=TODAY + timedelta(days=7))
    later = make_checks(Permits=TODAY + timedelta(days=8))
    assert assess(EVENT, soon, TODAY)["status"] == AT_RISK
    assert assess(EVENT, later, TODAY)["status"] == ON_TRACK


def test_missing_check_is_never_called_ready():
    with pytest.raises(DataProblem):
        assess(EVENT, make_checks()[:-1], TODAY)


def test_demo_events_match_claude_md():
    assert {e["city"]: e["status"] for e in all_events()} == {
        "Bengaluru": NOT_READY, "Mumbai": AT_RISK, "Hyderabad": ON_TRACK,
    }
    summit = all_events()[0]
    failed = {c["check_name"] for c in summit["checks"] if c["result"] == FAILED}
    assert failed == {"AV vendor", "Safety plan"}


def test_headline_leads_with_the_worst_status():
    assert headline(all_events()) == ("Leadership Summit is not ready", NOT_READY)
    ready = {"name": "A", "status": READY}
    risky = {"name": "B", "status": AT_RISK}
    assert headline([ready, risky]) == ("B is at risk", AT_RISK)
    assert headline([risky, risky]) == ("2 events are at risk", AT_RISK)
    assert headline([ready]) == ("All events are ready", READY)
    assert headline([ready, {"name": "C", "status": ON_TRACK}])[0] == "All events are on track"


def test_ready_means_every_check_has_passed():
    for event in all_events():
        assert (event["status"] == READY) == (event["passed"] == len(event["checks"]))


def test_demo_quotations_match_claude_md():
    results = compare(data.for_event("quotations", "BLR"), date(2027, 1, 22))
    assert [(r["vendor"], r["score"], r["best_match"]) for r in results] == [
        ("Vendor B", 97.0, True), ("Vendor C", 92.4, False), ("Vendor A", None, False),
    ]


def test_reasons_stay_true_when_the_best_match_is_not_the_cheapest():
    base = {"backup_power": True, "ready_date": date(2027, 1, 19)}
    quotes = [{**base, "vendor": "Strong", "price": 102, "rating": 5.0},
              {**base, "vendor": "Cheap", "price": 100, "rating": 2.0}]
    best, other = compare(quotes, date(2027, 1, 22))
    assert best["vendor"] == "Strong"
    assert "Lowest price" not in best["why"]
    assert "more than" not in other["why"]


def test_no_best_match_when_nobody_is_eligible():
    quotes = [q for q in data.for_event("quotations", "BLR") if not q["backup_power"]]
    results = compare(quotes, date(2027, 1, 22))
    assert not any(r["best_match"] for r in results)
    assert compare([], date(2027, 1, 22)) == []


def test_late_setup_gets_no_setup_points():
    quote = {"vendor": "Late", "price": 100, "backup_power": True, "rating": 5.0,
             "ready_date": date(2027, 1, 25)}
    assert compare([quote], date(2027, 1, 22))[0]["score"] == 75.0


def test_decision_needs_an_eligible_vendor_a_name_and_a_reason():
    good = {"vendor": "B", "eligible": True}
    assert decision_problems(good, "Lokesh", "Has backup power") == []
    assert len(decision_problems(None, " ", "short")) == 3
    assert decision_problems({"vendor": "A", "eligible": False}, "Lokesh", "It is cheaper")


def test_open_items_are_unfinished_and_sorted():
    items = list_open_items()
    dates = [i["due_date"] for i in items]
    assert dates == sorted(dates)
    assert [i["item"] for i in items if i["overdue"]] == ["AV vendor", "Safety plan"]
    unfinished = sum(not c["done"] for c in data.load("checks"))
    assert len(items) == unfinished + len(data.load("tasks"))


def test_every_row_belongs_to_a_known_event():
    known = {e["event_id"] for e in data.load("events")}
    for table in data.COLUMNS:
        assert {row["event_id"] for row in data.load(table)} <= known


def test_bad_files_give_a_clear_message(tmp_path):
    with pytest.raises(DataProblem, match="missing from the data folder"):
        data.load("tasks", tmp_path)
    path = tmp_path / "tasks.csv"
    path.write_text("event_id,title\nBLR,Test\n", encoding="utf-8")
    with pytest.raises(DataProblem, match="missing the column"):
        data.load("tasks", tmp_path)
    path.write_text("event_id,title,owner,due_date\nBLR,Test,Asha,soon\n", encoding="utf-8")
    with pytest.raises(DataProblem, match="line 2"):
        data.load("tasks", tmp_path)
