"""The assistant's 5 tools. They only read data. None of them can change anything."""

from dataclasses import dataclass, field

from core import data
from core.documents import Passage, search
from core.formatting import count, day, money
from core.open_items import list_open_items as all_open_items
from core.quotations import compare
from core.readiness import DUE, DUE_SOON, FAILED, PASSED, all_events, headline
from core.settings import DEMO_DATE

ANY = "any"


@dataclass(frozen=True)
class ToolResult:
    """Python writes the headline and facts. The AI may only explain them."""

    tool: str
    label: str
    headline: str
    facts: list[str]
    page: str
    passages: list[Passage] = field(default_factory=list)


def get_programme_summary(**_) -> ToolResult:
    events = all_events()
    facts = [f"Today is {day(DEMO_DATE)}."]
    facts += [
        f"{e['name']}, {e['city']}, {day(e['event_date'])}, {e['guests']} guests: {e['status']}. "
        f"{e['passed']} of {len(e['checks'])} checks passed. {e['days_left']} days left. "
        f"Event lead: {e['event_lead']}."
        for e in events
    ]
    return ToolResult(
        "get_programme_summary", "Programme summary", headline(events)[0], facts, "views/home.py"
    )


def _reason(event: dict) -> str:
    """Say why the event has its status, using the rules in CLAUDE.md."""
    critical = [c["check_name"] for c in event["checks"]
                if c["result"] == FAILED and c["critical"]]
    failed = [c["check_name"] for c in event["checks"] if c["result"] == FAILED]
    soon = [c["check_name"] for c in event["checks"]
            if c["result"] == DUE and c["due_date"] <= DEMO_DATE + DUE_SOON]
    if critical:
        verb = "has" if len(critical) == 1 else "have"
        return f"Reason: {count(len(critical), 'critical check')} {verb} failed: " \
               f"{', '.join(critical)}."
    if failed:
        return f"Reason: these checks have failed: {', '.join(failed)}."
    if soon:
        return f"Reason: these checks are due within 7 days: {', '.join(soon)}."
    return "Reason: no check has failed and none is due within 7 days."


def get_event_readiness(event: str = ANY, **_) -> ToolResult:
    chosen = next((e for e in all_events() if e["name"] == event), None)
    if chosen is None:
        return get_programme_summary()
    due = sum(c["result"] == DUE for c in chosen["checks"])
    facts = [
        f"{chosen['name']} in {chosen['city']} on {day(chosen['event_date'])}: "
        f"{chosen['status']}. {chosen['days_left']} days left.",
        f"{chosen['passed']} checks passed, {chosen['failed']} failed and {due} still to do, "
        f"out of {len(chosen['checks'])}.",
        _reason(chosen),
    ]
    for c in chosen["checks"]:
        kind = "critical" if c["critical"] else "not critical"
        text = f"{c['check_name']} ({kind}): {c['result']}. Owner: {c['owner']}."
        if c["result"] != PASSED:
            was = "Was due" if c["result"] == FAILED else "Due"
            text += f" {was} {day(c['due_date'])}. Next step: {c['next_step']}."
        facts.append(text)
    return ToolResult(
        "get_event_readiness", "Event readiness",
        f"{chosen['name']} is {chosen['status'].lower()}", facts, "views/event_readiness.py",
    )


def compare_quotations(**_) -> ToolResult:
    event = next(e for e in data.load("events") if e["event_id"] == "BLR")
    quotes = compare(data.for_event("quotations", "BLR"), event["event_date"])
    facts = [
        f"These are AV quotations for {event['name']}. Backup power is a must-have.",
        "No vendor is approved by the app. A person decides on the Quotations page.",
    ]
    for q in quotes:
        if q["best_match"]:
            result = f"Best match, score {q['score']} of 100"
        elif q["eligible"]:
            result = f"Eligible, score {q['score']} of 100"
        else:
            result = "Not eligible, not scored"
        facts.append(
            f"{q['vendor']}: {money(q['price'])}. {result}. {q['why']} "
            f"Backup power: {'yes' if q['backup_power'] else 'no'}. "
            f"Ready {count(q['days_early'], 'day')} before the event. "
            f"Rating {q['rating']} of 5. Payment: {q['payment_terms']}."
        )
    best = next((q for q in quotes if q["best_match"]), None)
    title = "No vendor meets the must-have"
    if best:
        title = f"{best['vendor']} is the best match at {money(best['price'])}"
        cheapest = min(quotes, key=lambda q: q["price"])
        if cheapest is not best:
            facts.append(
                f"{cheapest['vendor']} is {money(best['price'] - cheapest['price'])} cheaper "
                f"than {best['vendor']}."
            )
    return ToolResult("compare_quotations", "Quotations", title, facts, "views/quotations.py")


def search_documents(question: str = "", **_) -> ToolResult:
    passages = search(question)
    return ToolResult(
        "search_documents", "Documents",
        "Found in the documents" if passages else "Not found in the documents",
        [f"{p.title}, page {p.page}, {p.section}: {p.text}" for p in passages],
        "views/documents.py", passages,
    )


def list_open_items(event: str = ANY, owner: str = ANY, **_) -> ToolResult:
    items = [
        i for i in all_open_items()
        if event in (ANY, i["event"]) and owner in (ANY, i["owner"])
    ]
    overdue = sum(i["overdue"] for i in items)
    scope = (f" for {owner}" if owner != ANY else "") + (f" at {event}" if event != ANY else "")
    if overdue:
        title = f"{count(overdue, 'item')} {'is' if overdue == 1 else 'are'} overdue{scope}"
    else:
        title = f"Nothing is overdue{scope}"
    facts = [f"{count(len(items), 'open item')}{scope}. {overdue} overdue."]
    facts += [
        f"{i['next_step']} ({i['event']}). Owner: {i['owner']}. Due {day(i['due_date'])}"
        f"{', overdue' if i['overdue'] else ''}."
        for i in items
    ]
    return ToolResult("list_open_items", "Open items", title, facts, "views/open_items.py")


TOOLS = {
    "get_programme_summary": (
        get_programme_summary,
        "Compares all events: dates, guests, leads and statuses. Not for one named event.",
    ),
    "get_event_readiness": (
        get_event_readiness,
        "How one named event is doing: its status, 8 checks, owners and next steps.",
    ),
    "compare_quotations": (
        compare_quotations, "The 3 AV vendors: prices, scores, eligibility and reasons."
    ),
    "search_documents": (
        search_documents,
        "Rules and facts in the venue agreement, AV requirements, vendor policy and safety plan, "
        "such as refunds, approvals, parking, evacuation and catering.",
    ),
    "list_open_items": (
        list_open_items, "Unfinished and overdue work, for one owner, one event or everyone."
    ),
}


def event_in(question: str) -> str | None:
    """The event named in the question by name or city, if there is exactly one."""
    text = question.lower()
    found = [
        e["name"] for e in data.load("events")
        if e["name"].lower() in text or e["city"].lower() in text
    ]
    return found[0] if len(found) == 1 else None


def run_tool(name: str, event: str, owner: str, question: str) -> ToolResult:
    """Run one allowed tool. Unknown events and owners are ignored."""
    events = {e["name"] for e in data.load("events")}
    named = event_in(question)
    if name in ("get_programme_summary", "get_event_readiness") and named:
        # The heading must be about the event the person named, whatever the AI chose.
        name, event = "get_event_readiness", named
    owners = {i["owner"] for i in all_open_items()}
    return TOOLS[name][0](
        event=event if event in events else ANY,
        owner=owner if owner in owners else ANY,
        question=question,
    )
