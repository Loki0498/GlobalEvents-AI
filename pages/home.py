import streamlit as st

from core.formatting import count, day
from core.open_items import list_open_items
from core.readiness import FAILED, NOT_READY, READY, all_events
from core.settings import PROGRAMME

events = all_events()
items = list_open_items()
blocked = [e for e in events if e["status"] == NOT_READY]
ready = [e for e in events if e["status"] == READY]
overdue = [i for i in items if i["overdue"]]

st.title(PROGRAMME)
if blocked:
    names = ", ".join(e["name"] for e in blocked)
    st.subheader(f"{count(len(blocked), 'event')} not ready: {names}")
else:
    st.subheader("No event is blocked")

columns = st.columns(4)
columns[0].metric("Events ready", f"{len(ready)} of {len(events)}")
columns[1].metric("Next event", f"{events[0]['days_left']} days", help=events[0]["name"])
columns[2].metric("Overdue items", len(overdue))
columns[3].metric("Open items", len(items))

st.header("Needs attention today")
failed = [(e, c) for e in events for c in e["checks"] if c["result"] == FAILED]
if not failed:
    st.success("Nothing is overdue today.")
for event, check in failed:
    with st.container(border=True):
        st.markdown(f"**{check['check_name']}**, {event['name']}")
        st.write(f"{check['next_step']}.")
        st.caption(f"Owner: {check['owner']}. Was due {day(check['due_date'])}.")

st.header("Try the demo")
st.page_link("pages/event_readiness.py", label="Can the Bengaluru summit go ahead?")
st.page_link("pages/quotations.py", label="Why not choose the cheapest quotation?")
