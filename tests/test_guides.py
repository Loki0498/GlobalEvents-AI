"""Check the safety guides with pretend embeddings. No key and no internet."""

import json
import re

import numpy as np
import pytest

from core import ai, guides
from core.answers import ANSWERED, NOT_FOUND, PASSAGES_ONLY, UNCLEAR
from core.data import DataProblem
from core.documents import FOLDER as EVENT_DOCUMENTS
from scripts import build_guides, evaluate_guides

ROWS = [
    {"file": "large_venues.pdf", "page": 69, "text": "Seating rows need 305mm of clear space."},
    {"file": "large_venues.pdf", "page": 72, "text": "A person must not be left alone in a refuge."},
    {"file": "open_air_events.pdf", "page": 40, "text": "Keep generators away from the public."},
]
TOPICS = [("seat", "chair", "row"), ("refuge", "disabled"), ("generator", "engine")]


class FakeEmbedder:
    """Texts about the same topic get the same numbers, even with different words."""

    def embed_query(self, text):
        vector = np.full(guides.DIMENSIONS, 0.01)
        for i, topic in enumerate(TOPICS):
            vector[i] = 1.0 if any(word in text.lower() for word in topic) else 0.01
        return vector.tolist()

    def embed_documents(self, texts):
        return [self.embed_query(text) for text in texts]


def clear():
    for saved in (guides.load, guides._words, guides._store):
        saved.cache_clear()


@pytest.fixture
def small_guides(tmp_path, monkeypatch):
    vectors = np.array(FakeEmbedder().embed_documents([r["text"] for r in ROWS]))
    build_guides.save(ROWS, vectors, tmp_path)
    monkeypatch.setattr(guides, "FOLDER", tmp_path)
    monkeypatch.setattr(guides, "embedder", lambda key: FakeEmbedder())
    clear()
    yield tmp_path
    clear()


def test_meaning_finds_what_words_miss(small_guides, fake_gemini):
    question = "How far apart should chairs be?"
    assert guides.search_by_words(question) == []
    assert guides.search_by_meaning(question)[0].page == 69


def test_a_checked_answer_shows_its_source(small_guides, fake_gemini):
    fake_gemini.reply = {"found": True, "answer": "Leave 305mm.", "sources": [1]}
    answer, how = guides.answer_from_guides("How far apart should chairs be?")
    assert (answer.result, how) == (ANSWERED, guides.MEANING)
    assert [(p.title, p.page) for p in answer.passages] == [("Large places of assembly", 69)]


def test_an_invented_number_is_not_shown(small_guides, fake_gemini):
    fake_gemini.reply = {"found": True, "answer": "Leave 999mm.", "sources": [1]}
    answer, _ = guides.answer_from_guides("How far apart should chairs be?")
    assert answer.result == PASSAGES_ONLY and "999" not in answer.text


def test_a_question_the_guides_do_not_cover(small_guides, fake_gemini):
    fake_gemini.reply = {"found": False, "answer": "", "sources": []}
    assert guides.answer_from_guides("Who won the cricket?")[0].result == UNCLEAR


def test_without_a_key_it_searches_by_words(small_guides):
    answer, how = guides.answer_from_guides("generators and the public")
    assert (answer.result, how) == (PASSAGES_ONLY, guides.WORDS)
    assert answer.passages[0].page == 40
    assert guides.answer_from_guides("wifi password")[0].result == NOT_FOUND


def test_if_embeddings_fail_it_searches_by_words(small_guides, fake_gemini, monkeypatch, caplog):
    def broken(key):
        raise RuntimeError(f"bad key {key}")

    monkeypatch.setattr(guides, "embedder", broken)
    guides._store.cache_clear()
    fake_gemini.reply = {"found": True, "answer": "Keep them away.", "sources": [1]}
    answer, how = guides.answer_from_guides("generators and the public")
    assert (answer.result, how) == (ANSWERED, guides.WORDS)
    assert "not-a-real-key" not in caplog.text


def test_damaged_files_give_a_clear_message(small_guides):
    (small_guides / "vectors.npy").write_bytes(b"broken")
    guides.load.cache_clear()
    with pytest.raises(DataProblem):
        guides.load()


def test_pdfs_are_split_into_passages_with_their_page(tmp_path):
    for new, old in zip(guides.GUIDES, sorted(EVENT_DOCUMENTS.glob("*.pdf"))):
        (tmp_path / new).write_bytes(old.read_bytes())
    rows = build_guides.split(tmp_path)
    assert {r["file"] for r in rows} == set(guides.GUIDES)
    assert all(r["page"] >= 1 for r in rows)
    assert all(build_guides.SHORTEST_PASSAGE <= len(r["text"]) <= build_guides.LONGEST_PASSAGE
               for r in rows)


def test_building_carries_on_after_it_stops(tmp_path):
    texts = [f"passage {i}" for i in range(45)]

    class Limited(FakeEmbedder):
        calls = 0

        def embed_documents(self, batch):
            self.calls += 1
            if self.calls > 1:
                raise RuntimeError("429 RESOURCE_EXHAUSTED secret-key")
            return super().embed_documents(batch)

    waits = []
    with pytest.raises(SystemExit) as stop:
        build_guides.embed(texts, Limited(), waits.append, tmp_path)
    assert "free limit" in str(stop.value) and "secret-key" not in str(stop.value)
    assert (tmp_path / "unfinished.npz").exists()

    asked = []

    class Working(FakeEmbedder):
        def embed_documents(self, batch):
            asked.extend(batch)
            return super().embed_documents(batch)

    assert len(build_guides.embed(texts, Working(), waits.append, tmp_path)) == 45
    assert asked == texts[20:]


def test_the_score_is_honest(small_guides, fake_gemini, monkeypatch, tmp_path):
    questions = [
        evaluate_guides.Question("How far apart should chairs be?", ("305mm",), "305"),
        evaluate_guides.Question("How far apart should engines be?", ("9 metres",), "9"),
        evaluate_guides.Question("Who won the cricket?"),
    ]
    monkeypatch.setattr(evaluate_guides, "QUESTIONS", questions)
    fake_gemini.reply = {"found": True, "answer": "Leave 305mm.", "sources": [1]}
    report = evaluate_guides.evaluate(wait=lambda seconds: None)
    assert (report["words"], report["meaning"], report["searched"]) == (0, 1, 1)
    assert (report["passed"], report["total"]) == (1, 2)  # The cricket answer is wrong.

    readme = tmp_path / "README.md"
    readme.write_text(f"a\n{evaluate_guides.START}\nold\n{evaluate_guides.END}\nb\n", "utf-8")
    evaluate_guides.save(report, tmp_path / "scores.json", readme)
    text = readme.read_text("utf-8")
    assert "1 of 2" in text and "engines" in text and "old" not in text
    assert json.loads((tmp_path / "scores.json").read_text("utf-8"))["passed"] == 1


@pytest.mark.skipif(not guides.ready(), reason="run scripts/build_guides.py first")
def test_saved_guides_are_complete():
    clear()
    passages, vectors = guides.load()
    assert {p.file for p in passages} == set(guides.GUIDES)
    assert len(passages) > 200 and np.isfinite(vectors).all() and np.abs(vectors).sum(1).all()
    for question in evaluate_guides.QUESTIONS:
        for part in (*question.passage, question.answer):
            re.compile(part)


def test_the_embedding_model_is_set_up_correctly():
    model = guides.embedder("not-a-real-key")
    assert model.output_dimensionality == guides.DIMENSIONS and model.model == guides.MODEL
    assert ai.api_key() is None
