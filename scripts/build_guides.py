"""Download 2 real guides, split them into passages and save an embedding for each one.

Run it once with: python scripts/build_guides.py
It needs a Gemini key and takes about 10 minutes, because the free limit is slow. If it stops,
run it again and it carries on.
"""

import json
import re
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader
from pypdf.errors import PyPdfError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core import ai  # noqa: E402
from core.guides import DIMENSIONS, FOLDER, GUIDES, MODEL, embedder  # noqa: E402

PDFS = FOLDER / "pdfs"
LONGEST_PASSAGE = 1400
OVERLAP = 150          # Repeated text, so a sentence cut in two is still whole once.
SHORTEST_PASSAGE = 120
BATCH = 20
SECONDS_BETWEEN = 18   # Keeps under the free limit for each minute.
SECONDS_AFTER_ERROR = 65
TRIES = 4


def download() -> None:
    PDFS.mkdir(parents=True, exist_ok=True)
    for file, guide in GUIDES.items():
        path = PDFS / file
        if path.exists():
            continue
        print(f"Downloading: {guide['title']}...", flush=True)
        try:
            request = urllib.request.Request(guide["url"], headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(request, timeout=60) as reply:
                content = reply.read()
        except OSError:
            content = b""
        if not content.startswith(b"%PDF"):
            sys.exit(
                f"\nThe download failed. Open this link in your browser:\n{guide['url']}\n"
                f"Save the PDF as {path}, then run this again."
            )
        path.write_bytes(content)


def split(folder: Path = PDFS) -> list[dict]:
    """One row for each passage: its guide, PDF page and text."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=LONGEST_PASSAGE, chunk_overlap=OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    pages = []
    for file in GUIDES:
        try:
            for number, page in enumerate(PdfReader(folder / file).pages, start=1):
                pages.append(Document(page.extract_text(), metadata={"file": file, "page": number}))
        except (OSError, PyPdfError):
            sys.exit(f"{file} can't be read. Delete it from {folder} and run this again.")
    rows = []
    for part in splitter.split_documents(pages):
        text = re.sub(r"\s+", " ", part.page_content).strip()
        if len(text) >= SHORTEST_PASSAGE:
            rows.append({**part.metadata, "text": text})
    return rows


def embed(texts: list[str], model, wait=time.sleep, folder: Path = FOLDER) -> np.ndarray:
    """Embed in small batches. Finished batches are kept if the script stops."""
    unfinished = folder / "unfinished.npz"
    done = np.zeros((0, DIMENSIONS), dtype=np.float32)
    if unfinished.exists():
        with np.load(unfinished, allow_pickle=False) as saved:
            if "\n".join(texts) == str(saved["texts"]):
                done = saved["vectors"]
                print(f"Carrying on after {len(done)} passages.")
    while len(done) < len(texts):
        batch = texts[len(done):len(done) + BATCH]
        for attempt in range(1, TRIES + 1):
            try:
                vectors = np.array(model.embed_documents(batch), dtype=np.float32)
                break
            except Exception as error:
                # Show the kind of problem only, so a key can never be printed.
                limit = "RESOURCE_EXHAUSTED" in str(error) or "429" in str(error)
                problem = "The free limit was reached" if limit else type(error).__name__
                if attempt == TRIES:
                    sys.exit(f"\n{problem}. Your progress is saved. Run this again later.")
                print(f"  {problem}. Waiting {SECONDS_AFTER_ERROR} seconds...", flush=True)
                wait(SECONDS_AFTER_ERROR)
        if vectors.shape != (len(batch), DIMENSIONS):
            sys.exit("Google sent an unexpected number of embeddings. Nothing was saved.")
        done = np.vstack([done, vectors])
        np.savez(unfinished, texts=np.array("\n".join(texts)), vectors=done)
        print(f"  {len(done)} of {len(texts)} passages", flush=True)
        if len(done) < len(texts):
            wait(SECONDS_BETWEEN)
    return done


def save(rows: list[dict], vectors: np.ndarray, folder: Path = FOLDER) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    credit = "Crown copyright, reused under the Open Government Licence v3.0"
    saved = {"credit": credit, "model": MODEL, "passages": rows}
    (folder / "passages.json").write_text(
        json.dumps(saved, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    np.save(folder / "vectors.npy", vectors.astype(np.float16), allow_pickle=False)
    (folder / "unfinished.npz").unlink(missing_ok=True)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    key = ai.api_key()
    if not key:
        sys.exit("No Gemini key found. Nothing was made.")
    download()
    rows = split()
    print(f"{len(rows)} passages to embed. This takes about "
          f"{round(len(rows) / BATCH * (SECONDS_BETWEEN + 2) / 60)} minutes.", flush=True)
    save(rows, embed([row["text"] for row in rows], embedder(key)))
    print(f"\nGUIDES READY: {len(rows)} passages from {len(GUIDES)} guides.")


if __name__ == "__main__":
    main()
