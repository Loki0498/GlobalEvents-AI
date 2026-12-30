"""Shared pieces of the design, so every page looks the same."""

import re
from pathlib import Path

import streamlit as st

from core.readiness import AT_RISK, NOT_READY, ON_TRACK, READY

STYLE = Path(__file__).resolve().parent.parent / "assets" / "style.css"

LONGEST_QUESTION = 200

# Every status has a word, an icon and a colour. Colour is never used alone.
STATUS_LOOK = {
    READY: ("green", ":material/check_circle:"),
    ON_TRACK: ("green", ":material/trending_up:"),
    AT_RISK: ("orange", ":material/warning:"),
    NOT_READY: ("red", ":material/cancel:"),
    "Best match": ("green", ":material/check_circle:"),
    "Eligible": ("gray", ":material/check:"),
    "Not eligible": ("red", ":material/cancel:"),
    "Check passed": ("green", ":material/check_circle:"),
    "AI answer not shown": ("orange", ":material/warning:"),
    "High": ("red", ":material/priority_high:"),
    "Medium": ("orange", ":material/warning:"),
    "Low": ("gray", ":material/info:"),
}


def apply_style() -> None:
    st.html(STYLE)


def status_badge(status: str) -> None:
    colour, icon = STATUS_LOOK[status]
    st.badge(status, color=colour, icon=icon)


def page_header(context: str, answer: str, summary: str, status: str | None = None) -> None:
    """The answer comes first: small context line, big sentence, short summary."""
    if context or status:
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            if status:
                status_badge(status)
            if context:
                st.markdown(f":gray[{context}]", width="content")
    st.title(answer, anchor=False)
    st.markdown(summary)


def plain(text: str) -> str:
    """Show text exactly as written, without treating symbols as formatting."""
    return re.sub(r"([\\`*_\[\]<>$#|~:])", r"\\\1", text)


def section(title: str) -> None:
    st.space("small")
    st.header(title, anchor=False)


def kpi_row(numbers: list[tuple[str, str]]) -> None:
    """Numbers side by side. They wrap to two per row on a phone."""
    with st.container(horizontal=True, gap="medium"):
        for label, value in numbers:
            st.metric(label, value, width=150)


def empty_state(message: str) -> None:
    st.markdown(f":gray[{message}]")


def work_item(title: str, detail: str, footnote: str) -> None:
    """One piece of work: what it is, what to do, and who does it."""
    st.markdown(f"**{title}**  \n{detail}  \n:gray[{footnote}]")


def table(headings: list[str], rows: list[list[str]], numbers: tuple[int, ...] = ()) -> None:
    """A plain table that wraps on a phone. Columns listed in numbers align right."""
    lines = [
        "| " + " | ".join(headings) + " |",
        "|" + "|".join("---:" if i in numbers else "---" for i in range(len(headings))) + "|",
    ]
    lines += ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows]
    st.markdown("\n".join(lines))


def source_card(title: str, page: int, heading: str, passage: str, link: str = "") -> None:
    """Where an answer comes from: the document, page and exact passage."""
    with st.container(border=True):
        st.markdown(f"**{title}, page {page}**  \n:gray[{heading}]  \n{plain(passage)}")
        if link:
            st.markdown(f"[Read page {page} in the guide]({link}#page={page})")


def question_box(name: str, label: str, button: str) -> str:
    """A question form. The question is kept in the page link, so it can be shared."""
    box = f"{name}_box"
    if box not in st.session_state:
        st.session_state[box] = st.query_params.get("q", "")[:LONGEST_QUESTION]
    with st.form(name, border=False):
        st.text_input(label, key=box, max_chars=LONGEST_QUESTION)
        if st.form_submit_button(button, type="primary"):
            st.query_params["q"] = st.session_state[box].strip()
    return st.query_params.get("q", "").strip()[:LONGEST_QUESTION]


def example_questions(name: str, examples: list[str]) -> None:
    """Questions to click. Clicking one fills the box and asks it."""

    def choose(question: str) -> None:
        st.session_state[f"{name}_box"] = question
        st.query_params["q"] = question

    section("Try a question")
    for example in examples:
        st.button(example, on_click=choose, args=(example,), type="tertiary")
