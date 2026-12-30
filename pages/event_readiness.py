import streamlit as st

from core import data
from core.formatting import count, day
from core.readiness import AT_RISK, FAILED, NOT_READY, all_events

events = {e["event_id"]: e for e in all_events()}

st.title("Event readiness")
chosen = st.selectbox(
    "Event",
    list(events),
    format_func=lambda key: f"{events[key]['name']}, {events[key]['city']}",
)
event = events[chosen]

summary = (
    f"{event['name']} is {event['status'].lower()}. "
    f"{event['passed']} of {len(event['checks'])} checks have passed."
)
if event["status"] == NOT_READY:
    st.error(summary)
elif event["status"] == AT_RISK:
    st.warning(summary)
else:
    st.success(summary)

st.caption(
    f"{day(event['event_date'])}, {event['venue']}, {event['guests']} guests. "
    f"{count(event['days_left'], 'day')} left. Event lead: {event['event_lead']}."
)

st.header("Failed checks")
failed = [c for c in event["checks"] if c["result"] == FAILED]
if not failed:
    st.write("No checks have failed.")
for check in failed:
    with st.container(border=True):
        label = "critical" if check["critical"] else "not critical"
        st.markdown(f"**{check['check_name']}** ({label})")
        st.write(f"{check['next_step']}.")
        st.caption(f"Owner: {check['owner']}. Was due {day(check['due_date'])}.")

st.header("All checks")
st.dataframe(
    [
        {
            "Check": c["check_name"],
            "Result": c["result"],
            "Critical": "Yes" if c["critical"] else "No",
            "Owner": c["owner"],
            "Due": day(c["due_date"]),
        }
        for c in event["checks"]
    ],
    hide_index=True,
)

st.header("Schedule")
st.dataframe(
    [
        {"Time": s["start_time"], "Activity": s["activity"], "Lead": s["lead"]}
        for s in data.for_event("schedule", chosen)
    ],
    hide_index=True,
)

st.header("Risks")
st.dataframe(
    [
        {"Risk": r["risk"], "Level": r["level"], "Action": r["action"], "Owner": r["owner"]}
        for r in data.for_event("risks", chosen)
    ],
    hide_index=True,
)
