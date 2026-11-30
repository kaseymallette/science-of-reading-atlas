"""The word "science of reading" versus its definition (README Section 6.6).

Three measures per document, each counted once per document:
    word use         how often the phrase "science of reading" appears
                     (count and per 10,000 words)
    word similarity  mean similarity of the document's passages to the bare phrase
                     "Science of Reading", embedded on its own with no definition
    definition similarity
                     mean similarity of the document's passages to Petscher et al.'s
                     (2020) definition (entry 10 of subject_definitions.md)

Per corpus, it gives the Pearson correlation across documents between word use and
definition similarity, and between word similarity and definition similarity.

It also splits each document's passages into those that use the phrase and those that
do not, and gives the mean definition similarity of each group.

Outputs (data/sor/):
    word_vs_definition_documents.csv   one row per document
    word_vs_definition_corpus.csv      one row per corpus: means over documents

Usage:
    uv run src/sor_word_vs_definition.py
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
EMB = DATA / "embeddings"
OUT = DATA / "sor"
MODEL = "BAAI/bge-small-en-v1.5"
SOR = "Science of Reading"
PHRASE = re.compile(r"science[\s-]+of[\s-]+reading", re.I)
CORPORA = {
    "SCH": "Scholarly research",
    "SCC": "Scholarly commentary",
    "LEG": "State legislation",
    "LIT": "State literacy",
    "PRS": "Trade press",
    "PNP": "Nonprofit newsrooms",
}


def main() -> None:
    csv.field_size_limit(10**9)
    P = np.load(EMB / "passages.npy")
    ids = (EMB / "passage_ids.txt").read_text().split()
    subjects = (EMB / "subjects.txt").read_text().strip().split("\n")
    definition = np.load(EMB / "subjects.npy")[subjects.index(SOR)]
    passages = {r["passage_id"]: r["text"] for r in csv.DictReader(
        (DATA / "passages.csv").open(encoding="utf-8"))}
    assert len(passages) == len(ids)

    model = SentenceTransformer(MODEL, device="cpu")
    word = model.encode([SOR], normalize_embeddings=True, convert_to_numpy=True)[0]

    sim_def = P @ definition
    sim_word = P @ word
    docs = np.array([pid.rsplit("-", 1)[0] for pid in ids])
    counts = np.array([len(PHRASE.findall(passages[pid])) for pid in ids])
    words = np.array([len(passages[pid].split()) for pid in ids])

    doc_ids = sorted(set(docs), key=lambda d: (list(CORPORA).index(d[:3]), d))
    rows = []
    for d in doc_ids:
        m = docs == d
        uses = m & (counts > 0)
        not_uses = m & (counts == 0)
        n = int(counts[m].sum())
        rows.append({
            "doc_id": d, "corpus": CORPORA[d[:3]],
            "word_count": n,
            "word_per_10k_words": round(n / words[m].sum() * 1e4, 2),
            "word_similarity": round(float(sim_word[m].mean()), 4),
            "definition_similarity": round(float(sim_def[m].mean()), 4),
            "passages": int(m.sum()),
            "passages_using_word": int(uses.sum()),
            "definition_similarity_passages_using_word":
                round(float(sim_def[uses].mean()), 4) if uses.any() else "",
            "definition_similarity_passages_not_using_word":
                round(float(sim_def[not_uses].mean()), 4) if not_uses.any() else "",
        })

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "word_vs_definition_documents.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    def mean(vals):
        vals = [v for v in vals if v != ""]
        return round(float(np.mean(vals)), 4) if vals else ""

    def corr(x, y):
        return round(float(np.corrcoef(x, y)[0, 1]), 2)

    corpus_rows = []
    for corpus in CORPORA.values():
        rs = [r for r in rows if r["corpus"] == corpus]
        using = [r for r in rs if r["word_count"]]
        corpus_rows.append({
            "corpus": corpus, "documents": len(rs),
            "documents_using_word": len(using),
            "word_count": sum(r["word_count"] for r in rs),
            "mean_word_per_10k_words": mean([r["word_per_10k_words"] for r in rs]),
            "mean_word_similarity": mean([r["word_similarity"] for r in rs]),
            "mean_definition_similarity": mean([r["definition_similarity"] for r in rs]),
            "mean_definition_similarity_passages_using_word":
                mean([r["definition_similarity_passages_using_word"] for r in using]),
            "mean_definition_similarity_passages_not_using_word":
                mean([r["definition_similarity_passages_not_using_word"] for r in using]),
            # Across the corpus's documents: does using the word more go with matching
            # the definition more?
            "corr_word_use_definition_similarity": corr(
                [r["word_per_10k_words"] for r in rs], [r["definition_similarity"] for r in rs]),
            "corr_word_similarity_definition_similarity": corr(
                [r["word_similarity"] for r in rs], [r["definition_similarity"] for r in rs]),
        })
    with (OUT / "word_vs_definition_corpus.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(corpus_rows[0]))
        w.writeheader()
        w.writerows(corpus_rows)
    for r in corpus_rows:
        print(r)


if __name__ == "__main__":
    main()
