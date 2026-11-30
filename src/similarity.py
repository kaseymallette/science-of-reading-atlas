"""Semantic similarity (README Section 5).

S = P @ Q.T: cosine similarity between every passage embedding (P, N x 384) and
every subject embedding (Q, 9 x 384); both are L2-normalized. Scores are kept
continuous, with no thresholds or normalization across subjects.

Outputs (data/similarity/):
    passage_similarity.csv  one row per passage, one score per subject (Section 5.3)
    corpus_summary.csv      distribution of scores per corpus and subject (Section 5.4)
    domain_summary.csv      the same, pooling each domain's two corpora
    corpus_pairs.csv        differences in mean and median between every pair of corpora

Usage:
    uv run src/similarity.py
"""

from __future__ import annotations

import csv
from itertools import combinations
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
EMB = DATA / "embeddings"
OUT = DATA / "similarity"

# Corpus order and domains (README Section 2.1), keyed by document-ID prefix.
CORPORA = {
    "SCH": ("Scholarly research", "Scholarly"),
    "SCC": ("Scholarly commentary", "Scholarly"),
    "LEG": ("State legislation", "Policy"),
    "LIT": ("State literacy", "Policy"),
    "PRS": ("Trade press", "Popular press"),
    "PNP": ("Nonprofit newsrooms", "Popular press"),
}
DOMAINS = ["Scholarly", "Policy", "Popular press"]
STAT_FIELDS = ["n_passages", "n_documents", "mean", "sd", "p10", "p25", "median", "p75", "p90"]


def describe(scores: np.ndarray, doc_ids: np.ndarray) -> dict:
    q = np.percentile(scores, [10, 25, 50, 75, 90])
    return {
        "n_passages": len(scores),
        "n_documents": len(np.unique(doc_ids)),
        "mean": round(float(scores.mean()), 4),
        "sd": round(float(scores.std(ddof=1)), 4),
        "p10": round(float(q[0]), 4),
        "p25": round(float(q[1]), 4),
        "median": round(float(q[2]), 4),
        "p75": round(float(q[3]), 4),
        "p90": round(float(q[4]), 4),
    }


def main() -> None:
    P = np.load(EMB / "passages.npy")
    Q = np.load(EMB / "subjects.npy")
    passage_ids = (EMB / "passage_ids.txt").read_text().split()
    subjects = (EMB / "subjects.txt").read_text().strip().split("\n")
    assert P.shape == (len(passage_ids), Q.shape[1]) and Q.shape[0] == len(subjects)

    S = P @ Q.T  # Section 5.1
    doc_ids = np.array([pid.rsplit("-", 1)[0] for pid in passage_ids])
    prefixes = np.array([d[:3] for d in doc_ids])
    OUT.mkdir(parents=True, exist_ok=True)

    with (OUT / "passage_similarity.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["passage_id", "doc_id", "corpus", "domain", *subjects])
        for pid, doc, pre, row in zip(passage_ids, doc_ids, prefixes, S):
            corpus, domain = CORPORA[pre]
            w.writerow([pid, doc, corpus, domain, *(f"{x:.6f}" for x in row)])

    corpus_stats: dict[tuple[str, str], dict] = {}
    with (OUT / "corpus_summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["corpus", "domain", "subject", *STAT_FIELDS])
        w.writeheader()
        for pre, (corpus, domain) in CORPORA.items():
            mask = prefixes == pre
            for j, subject in enumerate(subjects):
                stats = describe(S[mask, j], doc_ids[mask])
                corpus_stats[(corpus, subject)] = stats
                w.writerow({"corpus": corpus, "domain": domain, "subject": subject, **stats})

    domain_of = np.array([CORPORA[p][1] for p in prefixes])
    with (OUT / "domain_summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["domain", "subject", *STAT_FIELDS])
        w.writeheader()
        for domain in DOMAINS:
            mask = domain_of == domain
            for j, subject in enumerate(subjects):
                w.writerow({"domain": domain, "subject": subject,
                            **describe(S[mask, j], doc_ids[mask])})

    names = [c for c, _ in CORPORA.values()]
    with (OUT / "corpus_pairs.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["subject", "corpus_a", "corpus_b", "mean_a", "mean_b", "mean_diff",
                    "median_a", "median_b", "median_diff"])
        for subject in subjects:
            for a, b in combinations(names, 2):
                sa, sb = corpus_stats[(a, subject)], corpus_stats[(b, subject)]
                w.writerow([subject, a, b, sa["mean"], sb["mean"],
                            round(sa["mean"] - sb["mean"], 4), sa["median"], sb["median"],
                            round(sa["median"] - sb["median"], 4)])

    print(f"S: {S.shape[0]} passages x {S.shape[1]} subjects -> {OUT.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
