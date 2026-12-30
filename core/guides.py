"""Search 2 real UK government fire-safety guides by meaning, using LangChain and embeddings.

scripts/build_guides.py makes the data files once. The app then only has to turn each
question into numbers. If that fails, it searches by words instead.
"""

import json
import logging
from functools import lru_cache

import numpy as np

from core import ai
from core.answers import NOT_FOUND, PASSAGES_ONLY, Answer, write_answer
from core.data import DataProblem
from core.documents import Passage, WordIndex
from core.settings import DATA_FOLDER

FOLDER = DATA_FOLDER / "guides"
MODEL = "models/gemini-embedding-001"
DIMENSIONS = 768
MOST_PASSAGES = 4
MEANING, WORDS = "meaning", "words"

GUIDES = {
    "large_venues.pdf": {
        "title": "Large places of assembly",
        "url": "https://assets.publishing.service.gov.uk/media/5a7960eced915d0422067f1d/"
               "fsra-large-assembly.pdf",
    },
    "open_air_events.pdf": {
        "title": "Open air events and venues",
        "url": "https://assets.publishing.service.gov.uk/media/5a797a55e5274a6846909dc9/"
               "fsra-open-air.pdf",
    },
}


def embedder(key: str):
    """LangChain's link to Google's embedding model. It turns text into a list of numbers."""
    from langchain_google_genai import GoogleGenerativeAIEmbeddings

    return GoogleGenerativeAIEmbeddings(
        model=MODEL, google_api_key=key, output_dimensionality=DIMENSIONS,
        client_args={"timeout": ai.TIMEOUT_SECONDS},
    )


def ready() -> bool:
    return (FOLDER / "passages.json").exists() and (FOLDER / "vectors.npy").exists()


@lru_cache(maxsize=1)
def load() -> tuple[list[Passage], np.ndarray]:
    """Every passage, with its embedding in the same row."""
    try:
        saved = json.loads((FOLDER / "passages.json").read_text(encoding="utf-8"))
        vectors = np.load(FOLDER / "vectors.npy", allow_pickle=False).astype(np.float32)
        passages = [
            Passage(p["file"], GUIDES[p["file"]]["title"], p["page"], "UK government guide",
                    p["text"])
            for p in saved["passages"]
        ]
    except (OSError, ValueError, KeyError, TypeError):
        raise DataProblem("The saved safety guides are missing or can't be read.") from None
    if saved.get("model") != MODEL or vectors.shape != (len(passages), DIMENSIONS):
        raise DataProblem("The saved safety guides don't match. Run scripts/build_guides.py.")
    return passages, vectors


@lru_cache(maxsize=1)
def _words() -> WordIndex:
    return WordIndex(load()[0])


@lru_cache(maxsize=1)
def _store(key: str):
    """LangChain's vector store, filled with the saved embeddings."""
    from langchain_core.vectorstores import InMemoryVectorStore

    passages, vectors = load()
    store = InMemoryVectorStore(embedder(key))
    for i, (passage, vector) in enumerate(zip(passages, vectors)):
        store.store[str(i)] = {
            "id": str(i), "vector": vector.tolist(), "text": passage.text,
            "metadata": {"row": i},
        }
    return store


def search_by_words(question: str) -> list[Passage]:
    return _words().search(question, MOST_PASSAGES)


def search_by_meaning(question: str) -> list[Passage]:
    """The passages whose embeddings are closest to the question's."""
    key = ai.api_key()
    if not key:
        raise ai.AIUnavailable("No API key")
    try:
        found = _store(key).similarity_search(question, k=MOST_PASSAGES)
    except DataProblem:
        raise
    except Exception as error:
        # Log the kind of error only, so a key can never reach the log.
        logging.warning("Search by meaning failed: %s", type(error).__name__)
        raise ai.AIUnavailable("Search by meaning failed") from None
    return [load()[0][document.metadata["row"]] for document in found]


def answer_from_guides(question: str, use_ai: bool = True) -> tuple[Answer, str]:
    """Return a checked answer, and how the passages were found."""
    how, passages = WORDS, []
    use_ai = use_ai and bool(ai.api_key())
    if not question.strip():
        return Answer(NOT_FOUND, "Type a question first.", []), how
    if use_ai:
        try:
            passages, how = search_by_meaning(question), MEANING
        except ai.AIUnavailable:
            pass
    if how == WORDS:
        passages = search_by_words(question)
    if not passages:
        return Answer(NOT_FOUND, "No passage in the 2 guides matches these words.", []), how
    if not use_ai:
        return Answer(
            PASSAGES_ONLY, "These passages match your words. AI answers are switched off.",
            passages,
        ), how
    return write_answer(question, passages), how

