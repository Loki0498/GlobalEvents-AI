import streamlit as st

from core import ui
from core.brief import Brief, draft, make_pdf, numbers_to_check, problems_with
from core.formatting import day
from core.readiness import all_events

events = {e["event_id"]: e for e in all_events()}
asked_for = st.query_params.get("event")
chosen = st.selectbox(
    "Event",
    list(events),
    index=list(events).index(asked_for) if asked_for in events else 0,
    format_func=lambda key: f"{events[key]['name']}, {events[key]['city']}",
)
event = events[chosen]

ui.page_header(
    f"{day(event['event_date'])} · {event['venue']}, {event['city']}",
    f"Brief for {event['name']}",
    "Edit the draft, add your name, then create the PDF. The checks, schedule and risks are "
    "added from the event data, so they always match the app.",
    event["status"],
)

first_draft = draft(event)
with st.form(f"brief_{chosen}"):
    summary = st.text_area("Summary", first_draft.summary, height=140, max_chars=800)
    next_steps = st.text_area(
        "Next steps, one on each line", first_draft.next_steps, height=240, max_chars=1500
    )
    prepared_by = st.text_input("Your name", max_chars=60)
    if st.form_submit_button("Create PDF", type="primary"):
        brief = Brief(summary, next_steps, prepared_by)
        problems = problems_with(brief)
        if problems:
            st.session_state.pop("brief_pdf", None)
            st.error(" ".join(problems), icon=":material/error:")
        else:
            with st.spinner("Creating the PDF..."):
                st.session_state["brief_pdf"] = (
                    chosen, make_pdf(event, brief), numbers_to_check(event, brief)
                )

made_for, pdf, to_check = st.session_state.get("brief_pdf", (None, None, []))
if made_for == chosen:
    if to_check:
        st.warning(
            f"Not in the event data: {', '.join(to_check)}. Check this before you share the "
            "brief.",
            icon=":material/warning:",
        )
    st.success("Your PDF is ready.", icon=":material/check_circle:")
    st.download_button(
        "Download PDF", pdf, file_name=f"{event['name'].lower().replace(' ', '-')}-brief.pdf",
        mime="application/pdf", on_click="ignore", icon=":material/download:",
    )
    st.markdown(":gray[If you change the text, create the PDF again.]")
