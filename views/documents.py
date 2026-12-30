import streamlit as st

from core import ui
from core.ai_limit import ai_allowed, count_ai_answer
from core.answers import ANSWERED, NOT_FOUND, UNCLEAR, Answer, answer_question
from core.documents import FOLDER, TITLES
from core.formatting import count

EXAMPLES = [
    "What do our documents say about backup power?",
    "How much is refunded if we cancel?",
    "Who can approve a purchase above INR 6,00,000?",
    "What is the wifi password?",
]


def get_answer(question: str) -> Answer:
    """Keep answers for this visit, so the same question never costs a second AI call."""
    saved = st.session_state.setdefault("document_answers", {})
    if question not in saved:
        use_ai = ai_allowed()
        with st.spinner("Reading the documents..."):
            answer = answer_question(question, use_ai=use_ai)
        if use_ai and answer.passages:
            count_ai_answer()
        if answer.result not in (ANSWERED, NOT_FOUND):
            return answer  # Not saved, so searching again tries the AI again.
        saved[question] = answer
    return saved[question]


question = ui.question_box("documents", "Ask about the event documents", "Search documents")

if not question:
    ui.page_header(
        "Documents",
        "Ask a question, see the source",
        "Search the venue agreement, AV requirements, vendor policy and safety plan. Every "
        "answer shows the page it came from.",
    )
else:
    answer = get_answer(question)
    found_in = list(dict.fromkeys(p.title for p in answer.passages))
    if answer.result == NOT_FOUND:
        title = "Not found in the documents"
    elif answer.result == UNCLEAR:
        title = "No clear answer found"
    elif len(found_in) == 1:
        title = f"Found in the {found_in[0]}"
    else:
        title = f"Found in {count(len(found_in), 'document')}"
    ui.page_header(ui.plain(question), title, ui.plain(answer.text))
    if answer.result == ANSWERED:
        st.markdown(":gray[Written by AI from the passages below. Numbers checked.]")
    if answer.passages:
        ui.section("Closest passages" if answer.result == UNCLEAR else "Sources")
        for passage in answer.passages:
            ui.source_card(passage.title, passage.page, passage.section, passage.text)

ui.example_questions("documents", EXAMPLES)

ui.section("Download the 4 documents")
with st.container(horizontal=True):
    for file, title in TITLES.items():
        path = FOLDER / file
        if path.exists():
            st.download_button(
                title, path.read_bytes(), file_name=file, on_click="ignore",
                icon=":material/download:",
            )
