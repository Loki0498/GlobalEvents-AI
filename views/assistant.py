import streamlit as st

from core import ui
from core.ai_limit import ai_allowed, count_ai_answer
from core.assistant import ANSWERED, CANNOT, EXAMPLES, FACTS_ONLY, UNAVAILABLE, Reply, ask


def get_reply(question: str) -> Reply:
    """Keep replies for this visit, so the same question never costs a second AI answer."""
    saved = st.session_state.setdefault("assistant_replies", {})
    if question not in saved:
        use_ai = ai_allowed()
        with st.spinner("Checking the event data..."):
            reply = ask(question, use_ai=use_ai)
        if use_ai:
            count_ai_answer()
        if reply.result not in (ANSWERED, CANNOT):
            return reply  # Not saved, so asking again tries the AI again.
        saved[question] = reply
    return saved[question]


question = ui.question_box("assistant", "Ask about the events", "Ask assistant")

if not question:
    ui.page_header(
        "Assistant",
        "Ask about readiness, vendors or open work",
        "The assistant looks up the answer in this app and shows where it came from. It can't "
        "change anything.",
    )
else:
    reply = get_reply(question)
    if reply.tool:
        title = reply.tool.headline
    elif reply.result == UNAVAILABLE:
        title = "The assistant can't answer right now"
    else:
        title = "The assistant can't do that"
    ui.page_header(ui.plain(question), title, ui.plain(reply.text))

    if reply.tool:
        with st.container(horizontal=True, vertical_alignment="center"):
            if reply.result == ANSWERED and reply.tool.facts:
                ui.status_badge("Check passed")
                st.markdown(":gray[Every number matches the source.]", width="content")
            elif reply.result == FACTS_ONLY:
                ui.status_badge("AI answer not shown")

        ui.section("Source")
        st.markdown(f":gray[Tool used:] {reply.tool.label}")
        if reply.tool.passages:
            for passage in reply.tool.passages:
                ui.source_card(passage.title, passage.page, passage.section, passage.text)
        elif reply.tool.facts:
            with st.expander("Facts used", expanded=reply.result == FACTS_ONLY):
                st.markdown("\n".join(f"- {ui.plain(fact)}" for fact in reply.tool.facts))
        st.page_link(reply.tool.page, label="See the full page")

ui.example_questions("assistant", list(EXAMPLES))
