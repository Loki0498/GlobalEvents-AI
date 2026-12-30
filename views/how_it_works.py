import json

import streamlit as st

from core import ui
from core.data import DataProblem
from core.settings import DATA_FOLDER

guide_scores = DATA_FOLDER.parent / "evaluation" / "guides.json"

ui.page_header(
    "How it works",
    "Rules decide, AI explains",
    "Python works out every status and score. The AI only puts the result into words, and "
    "Python checks its numbers and sources before you see them.",
)

ui.section("What happens when you ask a question")
st.markdown(
    "1. **The AI picks a tool.** It has 5, and all of them can only read data.\n"
    "2. **Python runs the tool** and writes the heading from the facts, not from the AI.\n"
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

ui.section("How it searches documents")
st.markdown(
    "- **Documents** has 26 short passages, so Python matches words first. If nothing matches, "
    "the AI may read them all.\n"
    "- **Safety guides** has hundreds of passages, so it searches by meaning. Each passage is "
    "saved as a list of numbers called an embedding, and close numbers mean similar text.\n"
    "- Both show their source, and Python checks the numbers in the answer."
)
if guide_scores.exists():
    guide = json.loads(guide_scores.read_text(encoding="utf-8"))
    ui.table(
        ["Safety guides test", "Result"],
        [
            ["Right passage found by words", f"{guide['words']} of {guide['searched']}"],
            ["Right passage found by meaning", f"{guide['meaning']} of {guide['searched']}"],
            ["Final answers that were right", f"{guide['passed']} of {guide['total']}"],
        ],
    )

ui.section("What it can't do")
st.markdown(
    "- The checks cover numbers and sources, not every word of an answer.\n"
    "- Decisions last only for your browser session.\n"
    "- The safety guides are UK advice. Local rules can differ.\n"
    "- All event data is fictional."
)
st.link_button("See the code on GitHub", "https://github.com/Loki0498/GlobalEvents-AI")
