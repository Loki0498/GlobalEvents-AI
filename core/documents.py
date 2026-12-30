"""Read the PDFs and find the passages that match a question. No AI is used here."""

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
from pypdf import PdfReader
from pypdf.errors import PyPdfError

from core.data import DataProblem
from core.settings import DATA_FOLDER

FOLDER = DATA_FOLDER / "documents"
TITLES = {
    "venue_agreement.pdf": "Venue agreement",
    "av_requirements.pdf": "AV requirements",
    "vendor_policy.pdf": "Vendor policy",
    "safety_plan.pdf": "Event safety plan",
}

# The matching words must carry at least this share of the question's meaning.
ENOUGH_MATCH = 0.5
MOST_PASSAGES = 3

_HEADING = re.compile(r"^\d+\. (.+)$")
_FOOTER = re.compile(r"Fictional document for the|^Page \d+$")

_COMMON_WORDS = set(
    """a about after all am an and any are as at be been before being both but by can could did do
    document documents does each event event's for from get give has have how i if in into is it
    its just long many may me much must my need needed of on or our please say said should so some
    summit tell than that the their them there they this to up us want was we were what when where
    which who whom why will with would you your happen happens there's use own start begin available""".split()
)
# Different words that mean the same thing in these documents.
_SAME_MEANING = {
    "electricity": "power", "generator": "power", "blackout": "power", "outage": "power",
    "cost": "fee", "charge": "fee", "rent": "hire", "rental": "hire", "hall": "venue",
    "cancel": "cancellation", "mic": "microphone", "mics": "microphone", "quote": "quotation",
    "deposit": "advance", "upfront": "advance", "food": "catering", "caterer": "catering",
    "car": "parking", "park": "parking", "disabled": "accessibility",
    "wheelchair": "accessibility", "emergency": "evacuation", "evacuate": "evacuation",
    "people": "guest", "attendee": "guest", "seat": "capacity", "approve": "approval",
    "noise": "music", "film": "recording", "record": "recording",
}


@dataclass(frozen=True)
class Passage:
    file: str
    title: str
    page: int
    section: str
    text: str


def words(text: str) -> list[str]:
    """Useful words in a simple form, so "vendors" matches "vendor"."""
    result = []
    for word in re.findall(r"[a-z]+|\d[\d,:]*", text.lower()):
        if word in _COMMON_WORDS or len(word) < 2:
            continue
        if word not in _SAME_MEANING:
            for ending, least in (("ing", 7), ("ies", 6), ("ed", 6), ("s", 4)):
                if word.endswith(ending) and len(word) >= least and not word.endswith("ss"):
                    shorter = word.removesuffix(ending) + ("y" if ending == "ies" else "")
                    # Keep words such as "catering" that name a topic.
                    if ending != "ing" or shorter in _SAME_MEANING:
                        word = shorter
                    break
        result.append(_SAME_MEANING.get(word, word))
    return result


def read_passages(folder: Path = FOLDER) -> list[Passage]:
    """One passage for each numbered section, with its page number."""
    passages = []
    for file, title in TITLES.items():
        try:
            pages = PdfReader(folder / file).pages
            texts = [page.extract_text() for page in pages]
        except (OSError, PyPdfError):
            raise DataProblem(f"The document {file} is missing or can't be read.") from None
        for number, text in enumerate(texts, start=1):
            section, lines = None, []
            for line in [*text.splitlines(), "0. end"]:
                heading = _HEADING.match(line.strip())
                if heading:
                    if section:
                        passages.append(
                            Passage(file, title, number, section, " ".join(lines))
                        )
                    section, lines = heading.group(1).strip(), []
                elif section and not _FOOTER.search(line.strip()):
                    lines.append(line.strip())
    if not passages:
        raise DataProblem("No text was found in the documents.")
    return passages


class WordIndex:
    """Finds passages that share words with a question. Rare words count more."""

    def __init__(self, passages: list[Passage]):
        self.passages = passages
        # Heading words count twice.
        counted = [words(f"{p.section} {p.section} {p.text}") for p in passages]
        self.vocabulary = {w: i for i, w in enumerate(sorted(set().union(*counted)))}
        self.counts = np.zeros((len(passages), len(self.vocabulary)))
        for row, passage_words in enumerate(counted):
            for word in passage_words:
                self.counts[row, self.vocabulary[word]] += 1
        # A word found in few passages tells us more than a word found in many.
        self.weights = np.log((len(passages) + 1) / ((self.counts > 0).sum(axis=0) + 0.5))

    def search(self, question: str, most: int = MOST_PASSAGES) -> list[Passage]:
        """Return the matching passages, best first. An empty list means not found."""
        asked = list(dict.fromkeys(words(question)))
        known = [self.vocabulary[word] for word in asked if word in self.vocabulary]
        if not known:
            return []
        # A word that is in no document counts against the match.
        unknown_weight = np.log((len(self.passages) + 1) / 0.5) * (len(asked) - len(known))
        total = self.weights[known].sum() + unknown_weight
        found = self.counts[:, known]
        share = ((found > 0) * self.weights[known]).sum(axis=1) / total
        strength = (found / (found + 1.0) * self.weights[known]).sum(axis=1)
        order = np.argsort(-strength, kind="stable")
        good = [i for i in order if share[i] >= ENOUGH_MATCH][:most]
        return [self.passages[i] for i in good]


@lru_cache(maxsize=1)
def _index() -> WordIndex:
    return WordIndex(read_passages())


def all_passages() -> list[Passage]:
    return list(_index().passages)


def search(question: str) -> list[Passage]:
    """Return up to 3 matching passages from the 4 event documents, best first."""
    return _index().search(question)
