import streamlit as st

from core import ai, ui
from core.answers import ANSWERED, NOT_FOUND, Answer, answer_question
from core.documents import FOLDER, TITLES
from core.formatting import count

LONGEST_QUESTION = 200
MOST_AI_ANSWERS = 20  # For each visitor, so one person can't use up the free quota.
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
        used = st.session_state.get("ai_answers_used", 0)
        use_ai = used < MOST_AI_ANSWERS
        with st.spinner("Reading the documents..."):
            answer = answer_question(question, use_ai=use_ai)
        if use_ai and ai.api_key() and answer.passages:
            st.session_state["ai_answers_used"] = used + 1
        if answer.result not in (ANSWERED, NOT_FOUND):
            return answer  # Not saved, so searching again tries the AI again.
        saved[question] = answer
    return saved[question]


def choose(question: str) -> None:
    st.session_state["question_box"] = question
    st.query_params["q"] = question


if "question_box" not in st.session_state:
    st.session_state["question_box"] = st.query_params.get("q", "")[:LONGEST_QUESTION]

with st.form("search", border=False):
    st.text_input(
        "Ask about the event documents", key="question_box", max_chars=LONGEST_QUESTION
    )
    if st.form_submit_button("Search documents", type="primary"):
        st.query_params["q"] = st.session_state["question_box"].strip()

question = st.query_params.get("q", "").strip()[:LONGEST_QUESTION]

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
    elif len(found_in) == 1:
        title = f"Found in the {found_in[0]}"
    else:
        title = f"Found in {count(len(found_in), 'document')}"
    ui.page_header(ui.plain(question), title, ui.plain(answer.text))
    if answer.result == ANSWERED:
        st.markdown(":gray[Written by AI from the passages below. Numbers checked.]")
    if answer.passages:
        ui.section("Closest passages" if answer.result == NOT_FOUND else "Sources")
        for passage in answer.passages:
            ui.source_card(passage.title, passage.page, passage.section, passage.text)

ui.section("Try a question")
for example in EXAMPLES:
    st.button(example, on_click=choose, args=(example,), type="tertiary")

ui.section("Download the 4 documents")
with st.container(horizontal=True):
    for file, title in TITLES.items():
        path = FOLDER / file
        if path.exists():
            st.download_button(
                title, path.read_bytes(), file_name=file, on_click="ignore",
                icon=":material/download:",
            )
