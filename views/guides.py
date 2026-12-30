import streamlit as st

from core import ui
from core.ai_limit import ai_allowed, count_ai_answer
from core.answers import ANSWERED, NOT_FOUND, UNCLEAR, Answer
from core.guides import GUIDES, MEANING, answer_from_guides, ready

EXAMPLES = [
    "How much space is needed between rows of chairs?",
    "How much floor space does each standing guest need?",
    "Should a disabled guest wait alone in a refuge?",
    "How wide should the way out be if a guest uses a wheelchair?",
]


def get_answer(question: str) -> tuple[Answer, str]:
    """Keep answers for this visit, so the same question never costs a second AI call."""
    saved = st.session_state.setdefault("guide_answers", {})
    if question not in saved:
        use_ai = ai_allowed()
        with st.spinner("Reading the guides..."):
            answer, how = answer_from_guides(question, use_ai=use_ai)
        if use_ai:
            count_ai_answer()
        if answer.result != ANSWERED:
            return answer, how  # Not saved, so searching again tries the AI again.
        saved[question] = answer, how
    return saved[question]


question = ui.question_box("guides", "Ask about event fire safety", "Search guides")

if not ready():
    ui.page_header(
        "Safety guides", "The guides are not here yet",
        "Run `python scripts/build_guides.py` once to add them. Every other page works.",
    )
elif not question:
    ui.page_header(
        "Safety guides",
        "Search real fire-safety advice",
        "Ask in your own words. Answers come from 2 long UK government guides and link to the "
        "exact page.",
    )
else:
    answer, how = get_answer(question)
    title = {
        ANSWERED: "Found in the guides",
        NOT_FOUND: "Not found in the guides",
        UNCLEAR: "No clear answer in the guides",
    }.get(answer.result, "Closest passages found")
    ui.page_header("", title, ui.plain(answer.text))
    if answer.result == ANSWERED:
        st.markdown(":gray[Written by AI from the passages below. Numbers checked.]")
    if answer.passages:
        ui.section("Sources" if answer.result == ANSWERED else "Closest passages")
        st.markdown(f":gray[Found by matching {'meaning' if how == MEANING else 'words'}.]")
        for p in answer.passages:
            ui.source_card(p.title, p.page, p.section, p.text, GUIDES[p.file]["url"])

if ready():
    ui.example_questions("guides", EXAMPLES)

ui.section("About these guides")
st.markdown(
    "They were written for England and Wales in 2006 and 2007, so check your local rules and ask "
    "a fire-safety professional before you act. Page numbers are the PDF's own."
)
st.markdown("\n".join(
    f"- [Fire safety risk assessment: {g['title'].lower()}]({g['url']})" for g in GUIDES.values()
))
st.markdown(
    ":gray[Crown copyright. Reused under the] [Open Government Licence v3.0]"
    "(https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/):gray[.]"
)
