"""Decide whether an event is ready. The rules are written in CLAUDE.md."""

from datetime import date, timedelta

from core import data
from core.data import DataProblem
from core.formatting import count
from core.settings import DEMO_DATE

PASSED, DUE, FAILED = "Passed", "Due", "Failed"
READY, ON_TRACK, AT_RISK, NOT_READY = "Ready", "On track", "At risk", "Not ready"

CRITICAL_CHECKS = {"Venue contract", "AV vendor", "Safety plan", "Permits"}
ALL_CHECKS = CRITICAL_CHECKS | {"Catering", "Budget", "Staffing", "Guest list"}
DUE_SOON = timedelta(days=7)


def check_result(done: bool, due_date: date, today: date = DEMO_DATE) -> str:
    if done:
        return PASSED
    return FAILED if due_date < today else DUE


def event_status(checks: list[dict], today: date = DEMO_DATE) -> str:
    """The first matching rule wins."""
    if any(c["result"] == FAILED and c["critical"] for c in checks):
        return NOT_READY
    failed = any(c["result"] == FAILED for c in checks)
    due_soon = any(c["result"] == DUE and c["due_date"] <= today + DUE_SOON for c in checks)
    if failed or due_soon:
        return AT_RISK
    return READY if all(c["result"] == PASSED for c in checks) else ON_TRACK


def reason(event: dict, today: date = DEMO_DATE) -> str:
    """One sentence that explains the status, using the same rules."""
    checks = event["checks"]
    critical = [c["check_name"] for c in checks if c["result"] == FAILED and c["critical"]]
    failed = [c["check_name"] for c in checks if c["result"] == FAILED]
    soon = [
        c["check_name"] for c in checks
        if c["result"] == DUE and c["due_date"] <= today + DUE_SOON
    ]
    if critical:
        verb = "has" if len(critical) == 1 else "have"
        return f"{count(len(critical), 'critical check')} {verb} failed: {', '.join(critical)}."
    if failed:
        verb = "has" if len(failed) == 1 else "have"
        return f"{count(len(failed), 'check')} {verb} failed: {', '.join(failed)}."
    if soon:
        verb = "is" if len(soon) == 1 else "are"
        return f"{count(len(soon), 'check')} {verb} due within 7 days: {', '.join(soon)}."
    if event["status"] == READY:
        return "All checks have passed."
    return "No check has failed and none is due within 7 days."


def assess(event: dict, check_rows: list[dict], today: date = DEMO_DATE) -> dict:
    """Return the event with its status and its checks, worst first."""
    names = [row["check_name"] for row in check_rows]
    if set(names) != ALL_CHECKS or len(names) != len(ALL_CHECKS):
        raise DataProblem(f"{event['name']} must have each of the 8 readiness checks once.")

    checks = [
        {
            **row,
            "critical": row["check_name"] in CRITICAL_CHECKS,
            "result": check_result(row["done"], row["due_date"], today),
        }
        for row in check_rows
    ]
    order = {FAILED: 0, DUE: 1, PASSED: 2}
    checks.sort(key=lambda c: (order[c["result"]], not c["critical"], c["due_date"]))
    return {
        **event,
        "status": event_status(checks, today),
        "checks": checks,
        "passed": sum(c["result"] == PASSED for c in checks),
        "failed": sum(c["result"] == FAILED for c in checks),
        "days_left": (event["event_date"] - today).days,
    }


def all_events(today: date = DEMO_DATE) -> list[dict]:
    check_rows = data.load("checks")
    events = [
        assess(event, [r for r in check_rows if r["event_id"] == event["event_id"]], today)
        for event in data.load("events")
    ]
    return sorted(events, key=lambda e: e["event_date"])


def headline(events: list[dict]) -> tuple[str, str]:
    """Return one sentence that answers "are we ready?", and its status."""
    for status in (NOT_READY, AT_RISK):
        names = [e["name"] for e in events if e["status"] == status]
        if len(names) == 1:
            return f"{names[0]} is {status.lower()}", status
        if names:
            return f"{len(names)} events are {status.lower()}", status
    if all(e["status"] == READY for e in events):
        return "All events are ready", READY
    return "All events are on track", ON_TRACK
