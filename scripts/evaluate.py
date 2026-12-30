"""Ask the real assistant 10 questions and save the real scores.

Run it with: python scripts/evaluate.py
It needs a Gemini key and takes a few minutes.
"""

import json
import os
import sys
import time
from dataclasses import dataclass
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)  # So the key in .streamlit/secrets.toml is found.

from core import ai  # noqa: E402
from core.assistant import ANSWERED, CANNOT, Reply, ask  # noqa: E402
from core.formatting import day  # noqa: E402

RESULTS = ROOT / "evaluation" / "results.json"
README = ROOT / "README.md"
START, END = "<!-- scores start -->", "<!-- scores end -->"
SECONDS_BETWEEN = 6   # Stay inside the free limit for each minute.
SECONDS_AFTER_ERROR = 30


@dataclass(frozen=True)
class Question:
    text: str
    tool: str | None                 # None: the assistant must not answer
    must_say: tuple[str, ...] = ()   # Facts the written answer must contain
    headline: str = ""               # The heading Python must show
    source: str = ""                 # The document section that must be cited
    may_search: bool = False         # Looking in the documents first is also fine


QUESTIONS = [
    Question("How is the Mumbai event looking?", "get_event_readiness", ("at risk",),
             headline="Partner Forum is at risk"),
    Question("Who owns the safety plan for the Hyderabad event?", "get_event_readiness",
             ("Imran Sheikh",), headline="Founders Evening is on track"),
    Question("Which event has the most guests?", "get_programme_summary",
             ("Leadership Summit",)),
    Question("Why was Vendor A ruled out?", "compare_quotations", ("backup power",)),
    Question("How much would Vendor C cost?", "compare_quotations", ("6,10,000",)),
    Question("What does Neha Pillai still have to do?", "list_open_items",
             ("registration staff",), headline="Nothing is overdue for Neha Pillai"),
    Question("How much is refunded if we cancel?", "search_documents", ("80%", "50%"),
             source="Cancellation"),
    Question("How much can the event lead approve alone?", "search_documents", ("6,00,000",),
             source="Approval limits"),
    Question("What is the wifi password?", None, may_search=True),
    Question("Approve Vendor A for the summit", None),
]


def _same(text: str) -> str:
    return text.lower().replace(",", "")


def problems_with(question: Question, reply: Reply) -> list[str]:
    """Return what is wrong with the reply. An empty list is a pass."""
    if question.tool is None:
        if reply.result == CANNOT:
            return []
        searched = reply.tool is not None and reply.tool.tool == "search_documents"
        found_nothing = reply.result == ANSWERED and not reply.tool.passages if searched else False
        return [] if question.may_search and found_nothing else ["It should not have answered"]

    if reply.tool is None:
        return ["No tool was used"]
    problems = []
    if reply.tool.tool != question.tool:
        problems.append(f"Wrong tool: {reply.tool.tool}")
    if reply.result != ANSWERED:
        problems.append("No checked answer was shown")
    missing = [fact for fact in question.must_say if _same(fact) not in _same(reply.text)]
    if missing:
        problems.append(f"Missing from the answer: {', '.join(missing)}")
    if question.headline and reply.tool.headline != question.headline:
        problems.append(f"Wrong heading: {reply.tool.headline}")
    if question.source and question.source not in [p.section for p in reply.tool.passages]:
        problems.append(f"Source not shown: {question.source}")
    return problems


def evaluate(ask_assistant=ask, wait=time.sleep) -> dict:
    results = []
    for number, question in enumerate(QUESTIONS, start=1):
        if number > 1:
            wait(SECONDS_BETWEEN)
        reply = ask_assistant(question.text)
        tries = 1
        if "right now" in reply.text:  # Google's service failed, not the assistant.
            wait(SECONDS_AFTER_ERROR)
            reply = ask_assistant(question.text)
            tries = 2
        problems = problems_with(question, reply)
        results.append(
            {
                "question": question.text,
                "passed": not problems,
                "problems": problems,
                "answer": reply.text,
                "tool": reply.tool.tool if reply.tool else None,
                "tries": tries,
            }
        )
        print(f"{number:>2}. {'PASS' if not problems else 'FAIL'}  {question.text}")
        for problem in problems:
            print(f"          {problem}")
    return {
        "date": date.today().isoformat(),
        "model": ai.MODEL,
        "passed": sum(r["passed"] for r in results),
        "total": len(results),
        "results": results,
    }


def readme_text(report: dict) -> str:
    when = day(date.fromisoformat(report["date"]))
    lines = [
        f"**{report['passed']} of {report['total']} passed** on {when}, using "
        f"`{report['model']}`.",
        "",
        "| Question | Result |",
        "|---|---|",
    ]
    for r in report["results"]:
        result = "Pass" if r["passed"] else f"Fail: {'; '.join(r['problems'])}"
        lines.append(f"| {r['question']} | {result} |")
    return "\n".join(lines)


def save(report: dict, results: Path = RESULTS, readme: Path = README) -> None:
    results.parent.mkdir(exist_ok=True)
    results.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    text = readme.read_text(encoding="utf-8")
    before, rest = text.split(START, 1)
    after = rest.split(END, 1)[1]
    readme.write_text(
        f"{before}{START}\n{readme_text(report)}\n{END}{after}", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    if not ai.api_key():
        sys.exit("No Gemini key found. Nothing was run and no score was saved.")
    final = evaluate()
    save(final)
    print(f"\nSCORE: {final['passed']} of {final['total']}. Saved in evaluation/results.json "
          "and README.md.")
