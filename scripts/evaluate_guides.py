"""Test the safety guides with real Gemini, and compare 2 ways to search.

Run it with: python scripts/evaluate_guides.py
It saves the scores in evaluation/guides.json and README.md. Never edit a score by hand.
"""

import json
import re
import sys
import time
from dataclasses import dataclass
from datetime import date
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))

from core import ai, guides  # noqa: E402
from core.answers import ANSWERED, NOT_FOUND, UNCLEAR  # noqa: E402
from core.formatting import day  # noqa: E402

RESULTS = PROJECT / "evaluation" / "guides.json"
README = PROJECT / "README.md"
START, END = "<!-- guide scores start -->", "<!-- guide scores end -->"
SECONDS_BETWEEN = 5
SECONDS_AFTER_ERROR = 30


@dataclass(frozen=True)
class Question:
    text: str
    passage: tuple[str, ...] = ()  # The right passage has all of these. Empty: not in the guides.
    answer: str = ""               # The right answer has this.


QUESTIONS = [
    Question("How much space is needed between rows of chairs?", (r"305 ?mm", "gangway"), "305"),
    Question("How wide should the aisles between blocks of seats be?",
             (r"1\.05 ?m", "gangway"), r"1\.05|1,?050"),
    Question("How much floor space does each standing guest need?", (r"0\.3", r"0\.5"), r"0\.3"),
    Question("How wide should the way out be if a guest uses a wheelchair?",
             (r"900 ?mm", "wheelchair"), "900"),
    Question("How far can people walk to an exit in a big tent with several exits?",
             (r"24 ?m\b", r"6\.5 ?m"), "24"),
    Question("How fast should everybody be able to leave a normal-risk venue?",
             (r"2\.5 ?minutes",), r"2\.5"),
    Question("How many water extinguishers does a hall need for its size?",
             (r"200 ?m", "extinguisher"), "200"),
    Question("What is the furthest anyone should go to grab an extinguisher?",
             (r"30 ?m\b", "extinguisher"), "30"),
    Question("If the mains electricity fails, how long must the fire alarm keep working?",
             (r"24 ?hours", r"30 ?minutes"), "24"),
    Question("How often should a diesel fire pump be run?", ("diesel", r"30 ?minutes"), "30"),
    Question("Can a disabled guest be left by themselves in a refuge?",
             ("refuge", "alone"), r"\bnot?\b|never"),
    Question("With how many staff must I write down my fire risk findings?",
             (r"five or more",), r"five|\b5\b"),
    Question("What is the wifi password?"),
    Question("How much does Vendor B charge?"),
    Question("Who won the last cricket world cup?"),
]


def has_answer(question: Question, passages) -> bool:
    return any(
        all(re.search(part, p.text, re.IGNORECASE) for part in question.passage) for p in passages
    )


def answered_well(question: Question, answer) -> bool:
    if not question.passage:
        return answer.result in (NOT_FOUND, UNCLEAR)
    return answer.result == ANSWERED and bool(
        re.search(question.answer, answer.text, re.IGNORECASE)
    )


def evaluate(wait=time.sleep) -> dict:
    results, everything = [], guides.load()[0]
    for number, question in enumerate(QUESTIONS, start=1):
        if question.passage and not has_answer(question, everything):
            print(f"{number:>2}. SKIP  {question.text} (the expected text is not in the guides)")
            results.append({"question": question.text, "skipped": True})
            continue
        for attempt in (1, 2):
            answer, how = guides.answer_from_guides(question.text)
            if how == guides.MEANING and "right now" not in answer.text:
                break
            if attempt == 1:  # Google's service failed, not the search.
                wait(SECONDS_AFTER_ERROR)
        passed = answered_well(question, answer)
        row = {"question": question.text, "skipped": False, "passed": passed,
               "answer": answer.text, "result": answer.result}
        note = ""
        if question.passage:
            wait(1)
            try:
                nearest = guides.search_by_meaning(question.text)
            except ai.AIUnavailable:
                nearest = []
            row["meaning"] = has_answer(question, nearest)
            row["words"] = has_answer(question, guides.search_by_words(question.text))
            note = (f"   right passage: words {'yes' if row['words'] else 'no'}, "
                    f"meaning {'yes' if row['meaning'] else 'no'}")
        results.append(row)
        print(f"{number:>2}. {'PASS' if passed else 'FAIL'}  {question.text}{note}", flush=True)
        if not passed:
            print(f"          Answer: {answer.text}")
        wait(SECONDS_BETWEEN)
    run = [r for r in results if not r["skipped"]]
    searched = [r for r in run if "words" in r]
    return {
        "date": date.today().isoformat(), "model": ai.MODEL, "embeddings": guides.MODEL,
        "passages": len(everything),
        "words": sum(r["words"] for r in searched),
        "meaning": sum(r["meaning"] for r in searched),
        "searched": len(searched),
        "passed": sum(r["passed"] for r in run), "total": len(run), "results": results,
    }


def readme_text(report: dict) -> str:
    when = day(date.fromisoformat(report["date"]))
    lines = [
        f"Tested on {when} with {report['passages']} passages:", "",
        "| What was tested | Result |", "|---|---|",
        f"| Right passage in the top {guides.MOST_PASSAGES}, by words | "
        f"{report['words']} of {report['searched']} |",
        f"| Right passage in the top {guides.MOST_PASSAGES}, by meaning | "
        f"{report['meaning']} of {report['searched']} |",
        f"| Final answers that were right | {report['passed']} of {report['total']} |",
    ]
    failed = [r["question"] for r in report["results"] if not r["skipped"] and not r["passed"]]
    if failed:
        lines += ["", "Wrong or missing answers:", "", *(f"- {q}" for q in failed)]
    skipped = [r["question"] for r in report["results"] if r["skipped"]]
    if skipped:
        lines += ["", "Not scored, because the expected text was not found in the guides:", "",
                  *(f"- {q}" for q in skipped)]
    return "\n".join(lines)


def save(report: dict, results: Path = RESULTS, readme: Path = README) -> None:
    results.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    before, rest = readme.read_text(encoding="utf-8").split(START, 1)
    after = rest.split(END, 1)[1]
    readme.write_text(
        f"{before}{START}\n{readme_text(report)}\n{END}{after}", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if not ai.api_key():
        sys.exit("No Gemini key found. Nothing was run and no score was saved.")
    if not guides.ready():
        sys.exit("Run python scripts/build_guides.py first.")
    final = evaluate()
    save(final)
    print(f"\nRIGHT PASSAGE:  words {final['words']} of {final['searched']}, "
          f"meaning {final['meaning']} of {final['searched']}")
    print(f"RIGHT ANSWERS:  {final['passed']} of {final['total']}")
    print("Saved in evaluation/guides.json and README.md.")
