import json

import streamlit as st

from core import ui
from core.data import DataProblem
from core.settings import DATA_FOLDER

ui.page_header(
    "How it works",
    "Rules decide, AI explains",
    "Python works out every status and score. The AI only puts the result into words, and "
    "Python checks those words before you see them.",
)

ui.section("What happens when you ask a question")
st.markdown(
    "1. **The AI picks a tool.** It has 5, and all of them can only read data.\n"
    "2. **Python runs the tool** and writes the heading, so the main answer never depends on "
    "the AI.\n"
    "3. **The AI writes a short explanation**, using only what the tool returned.\n"
    "4. **Python checks it.** Every number must be in the facts, and every source must be real."
)

ui.section("What happens when something goes wrong")
ui.table(
    ["Problem", "What the app does"],
    [
        ["The AI uses a number that isn't in the facts", "Hides its answer and shows the facts"],
        ["The documents don't cover a question", "Says \"Not found in the documents\""],
        ["Someone asks the assistant to approve a vendor", "Refuses, because no tool can do it"],
        ["Gemini is down or there is no key", "Shows the facts and passages without AI"],
        ["Someone types a wrong number in a brief", "Warns them, and prints the real figure"],
    ],
)

ui.section("How the AI scored")
try:
    report = json.loads(
        (DATA_FOLDER.parent / "evaluation" / "results.json").read_text(encoding="utf-8")
    )
    score = f"{report['passed']} of {report['total']}"
except (OSError, ValueError, KeyError):
    raise DataProblem("The saved test scores can't be read.") from None
st.metric("Fixed questions answered correctly", score)
st.markdown(
    f"These questions were put to the real `{report['model']}`. Failures are kept in the score. "
    "It shows how the AI did on one day, not how it will always do."
)
failed = [r for r in report["results"] if not r["passed"]]
if failed:
    with st.expander("Questions it failed"):
        st.markdown("\n".join(f"- {ui.plain(r['question'])}" for r in failed))

ui.section("What it can't do")
st.markdown(
    "- The checks cover numbers and sources, not every word of an answer.\n"
    "- Decisions last only for your browser session.\n"
    "- All data is fictional."
)
st.link_button("See the code on GitHub", "https://github.com/Loki0498/GlobalEvents-AI")
