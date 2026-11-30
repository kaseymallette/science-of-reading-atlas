"""Embeddings (README Section 4).

Encodes passages and subject areas locally with Sentence Transformers
(BAAI/bge-small-en-v1.5, 384 dimensions, L2-normalized, no retrieval prompts).

    uv run src/embed.py passages   # data/passages.csv -> data/embeddings/passages.npy
    uv run src/embed.py subjects   # subject_definitions.md -> data/embeddings/subjects.npy

Row order is saved alongside each matrix (passage_ids.txt, subjects.txt), and the
model revision used is recorded in data/embeddings/model.json.
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
PASSAGES = DATA / "passages.csv"
SUBJECTS = ROOT / "subject_definitions.md"
OUT = DATA / "embeddings"

MODEL = "BAAI/bge-small-en-v1.5"
BATCH_SIZE = 64


def load_model() -> SentenceTransformer:
    device = "cpu"  # deterministic and fast enough for a 33M-parameter model
    model = SentenceTransformer(MODEL, device=device)
    OUT.mkdir(parents=True, exist_ok=True)
    info = {
        "model": MODEL,
        "revision": getattr(model.model_card_data, "base_model_revision", None),
        "dimensions": model.get_sentence_embedding_dimension(),
        "max_seq_length": model.max_seq_length,
        "normalization": "L2",
        "prompt": None,
        "device": device,
    }
    (OUT / "model.json").write_text(json.dumps(info, indent=2) + "\n")
    return model


def encode(model: SentenceTransformer, texts: list[str]) -> np.ndarray:
    emb = model.encode(
        texts, batch_size=BATCH_SIZE, normalize_embeddings=True, convert_to_numpy=True,
        show_progress_bar=True, prompt=None,
    ).astype(np.float32)
    norms = np.linalg.norm(emb, axis=1)
    assert np.allclose(norms, 1.0, atol=1e-4), "embeddings are not L2-normalized"
    return emb


def embed_passages() -> None:
    csv.field_size_limit(10**9)
    rows = list(csv.DictReader(PASSAGES.open(encoding="utf-8")))
    model = load_model()
    emb = encode(model, [r["text"] for r in rows])
    np.save(OUT / "passages.npy", emb)
    (OUT / "passage_ids.txt").write_text("\n".join(r["passage_id"] for r in rows) + "\n")
    print(f"{emb.shape[0]} passages x {emb.shape[1]} -> {(OUT / 'passages.npy').relative_to(ROOT)}")


def load_subjects() -> list[tuple[str, str]]:
    """(name, definition) for each numbered "## N. Name" section of the markdown.

    The definition is the section's text before its "Source:" line."""
    md = SUBJECTS.read_text(encoding="utf-8")
    sections = re.findall(r"^## \d+\. (.+?)\s*\n(.*?)(?=^## |\Z)", md, re.M | re.S)
    subjects = []
    for name, body in sections:
        definition = " ".join(re.split(r"^Source:", body, flags=re.M)[0].split())
        subjects.append((name.strip(), definition))
    missing = [name for name, d in subjects if not d or d.startswith("PENDING")]
    if missing:
        raise SystemExit(f"Missing definitions in {SUBJECTS.name}: {', '.join(missing)}")
    return subjects


def embed_subjects() -> None:
    subjects = load_subjects()
    model = load_model()
    texts = [definition for _, definition in subjects]  # definition text only, no subject name (Section 4.2)
    emb = encode(model, texts)
    np.save(OUT / "subjects.npy", emb)
    (OUT / "subjects.txt").write_text("\n".join(name for name, _ in subjects) + "\n")
    print(f"{emb.shape[0]} subjects x {emb.shape[1]} -> {(OUT / 'subjects.npy').relative_to(ROOT)}")


if __name__ == "__main__":
    commands = {"passages": embed_passages, "subjects": embed_subjects}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        raise SystemExit("usage: embed.py passages|subjects")
    commands[sys.argv[1]]()
