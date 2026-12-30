import streamlit as st

from core import ui
from core.formatting import count, day
from core.open_items import list_open_items
from core.readiness import FAILED, ON_TRACK, READY, all_events, headline
from core.settings import PROGRAMME

events = all_events()
items = list_open_items()
failed = [(e, c) for e in events for c in e["checks"] if c["result"] == FAILED]
critical = sum(c["critical"] for _, c in failed)
next_event = events[0]

answer, status = headline(events)
timing = (
    f"{next_event['name']} in {next_event['city']} is next, on "
    f"{day(next_event['event_date'])}."
)
if critical:
    verb = "is" if critical == 1 else "are"
    timing = f"{count(critical, 'critical check')} {verb} overdue. {timing}"
st.markdown(
    "GlobalEvents Ops AI shows an events team what is ready, which vendor to choose and what "
    "their documents say."
)
ui.page_header(PROGRAMME, answer, timing, status)

ui.kpi_row(
    [
        ("Events on track", f"{sum(e['status'] in (READY, ON_TRACK) for e in events)} of {len(events)}"),
        ("Days to next event", str(next_event["days_left"])),
        ("Overdue items", str(sum(i["overdue"] for i in items))),
        ("Open items", str(len(items))),
    ]
)

ui.section("Needs attention today")
if not failed:
    ui.empty_state("Nothing needs attention today. No checks are overdue.")
for position, (event, check) in enumerate(failed):
    if position:
        st.divider()
    ui.work_item(
        f"{check['check_name']}, {event['name']}",
        f"{check['next_step']}.",
        f"{check['owner']} · was due {day(check['due_date'])}",
    )
    if check["check_name"] == "AV vendor" and event["event_id"] == "BLR":
        st.page_link("views/quotations.py", label="Compare quotations")

ui.section("Try these questions")
st.page_link("views/event_readiness.py", label="Can the Bengaluru summit go ahead?")
st.page_link("views/quotations.py", label="Why not choose the cheapest quotation?")
st.page_link(
    "views/documents.py",
    label="What do our documents say about backup power?",
    query_params={"q": "What do our documents say about backup power?"},
)
st.page_link("views/how_it_works.py", label="Can I trust the answers?")
