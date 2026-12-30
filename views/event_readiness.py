import streamlit as st

from core import data, ui
from core.formatting import count, day
from core.readiness import DUE, FAILED, PASSED, all_events, reason

events = {e["event_id"]: e for e in all_events()}

chosen = st.selectbox(
    "Event",
    list(events),
    format_func=lambda key: f"{events[key]['name']}, {events[key]['city']}",
)
event = events[chosen]
by_result = {
    result: [c for c in event["checks"] if c["result"] == result]
    for result in (FAILED, DUE, PASSED)
}

ui.page_header(
    f"{day(event['event_date'])} · {event['venue']}, {event['city']} · {event['guests']} guests",
    f"{event['name']} is {event['status'].lower()}",
    f"{reason(event)} {event['passed']} of {len(event['checks'])} checks have passed, with "
    f"{count(event['days_left'], 'day')} left. Event lead: {event['event_lead']}.",
    event["status"],
)

st.page_link("views/event_brief.py", label="Create a brief", query_params={"event": chosen})

ui.section("Failed checks")
if not by_result[FAILED]:
    ui.empty_state("No checks have failed.")
for position, check in enumerate(by_result[FAILED]):
    if position:
        st.divider()
    critical = " (critical)" if check["critical"] else ""
    ui.work_item(
        f"{check['check_name']}{critical}",
        f"{check['next_step']}.",
        f"{check['owner']} · was due {day(check['due_date'])}",
    )
    if check["check_name"] == "AV vendor" and chosen == "BLR":
        st.page_link("views/quotations.py", label="Compare quotations")

ui.section("Still to do")
if by_result[DUE]:
    ui.table(
        ["Check", "Next step", "Owner", "Due"],
        [
            [c["check_name"], c["next_step"], c["owner"], day(c["due_date"])]
            for c in by_result[DUE]
        ],
    )
else:
    ui.empty_state("No other checks are open.")

ui.section("Passed")
if by_result[PASSED]:
    st.markdown(", ".join(c["check_name"] for c in by_result[PASSED]) + ".")
else:
    ui.empty_state("No checks have passed yet.")

ui.section("Schedule")
schedule = data.for_event("schedule", chosen)
if schedule:
    ui.table(
        ["Time", "Activity", "Lead"],
        [[s["start_time"], s["activity"], s["lead"]] for s in schedule],
    )
else:
    ui.empty_state("No schedule has been added yet.")

ui.section("Risks")
risks = data.for_event("risks", chosen)
if not risks:
    ui.empty_state("No risks have been recorded.")
for position, risk in enumerate(risks):
    if position:
        st.divider()
    ui.status_badge(risk["level"])
    ui.work_item(risk["risk"], f"{risk['action']}.", risk["owner"])
