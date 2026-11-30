"""Word count and semantic similarity side by side, one row per document.

For each of the 10 terms there are two adjacent columns:
    <term>: uses        times the document uses the term (src/word_count.py)
    <term>: similarity  the document's mean cosine similarity to the term's
                        definition (src/similarity.py)

Reads data/word_count/document_counts.csv and data/similarity/document_similarity.csv.

Output:
    data/combined/document_uses_and_similarity.csv

Usage:
    uv run src/combine.py
"""

from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = DATA / "combined"


def main() -> None:
    counts = {r["doc_id"]: r for r in csv.DictReader(
        (DATA / "word_count" / "document_counts.csv").open(encoding="utf-8"))}
    sims = list(csv.DictReader(
        (DATA / "similarity" / "document_similarity.csv").open(encoding="utf-8")))
    terms = [k for k in next(iter(counts.values())) if k not in {"doc_id", "corpus", "words"}]
    assert all(t in sims[0] for t in terms), "term names differ between the two CSVs"
    assert {r["doc_id"] for r in sims} == set(counts) and len(counts) == 300

    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / "document_uses_and_similarity.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["doc_id", "title", "corpus", "domain", "words",
                    *[col for t in terms for col in (f"{t}: uses", f"{t}: similarity")]])
        for s in sims:  # README corpus order
            c = counts[s["doc_id"]]
            w.writerow([s["doc_id"], s["title"], s["corpus"], s["domain"], c["words"],
                        *[v for t in terms for v in (c[t], f"{float(s[t]):.4f}")]])
    print(f"{len(sims)} documents x {len(terms)} terms -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
