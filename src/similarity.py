"""Semantic similarity (README Section 5).

S = P @ Q.T: cosine similarity between every passage embedding (P, N x 384) and
every subject embedding (Q, 9 x 384); both are L2-normalized. Scores are kept
continuous, with no thresholds or normalization across subjects. The science of
reading definition (entry 10 of subject_definitions.md) is scored like the others
but is not a subject area, so it is left out of each document's highest and
lowest subject.

Each document's score for a subject is the mean of its passages' scores, so every
document counts once regardless of length. Corpora and domains are compared on
these document scores.

Outputs (data/similarity/):
    passage_similarity.csv   one row per passage, one score per subject (Section 5.3)
    document_similarity.csv  one row per document: mean score per subject
    corpus_summary.csv       distribution of document scores per corpus and subject
    domain_summary.csv       the same, pooling each domain's two corpora
    corpus_pairs.csv         differences in mean and median document score between
                             every pair of corpora
and document_report.md: mean similarity of each corpus to each definition, the
chart, and the 10 most similar documents for each definition.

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
MANIFEST = DATA / "manifest.csv"
OUT = DATA / "similarity"
REPORT = ROOT / "document_report.md"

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
SOR = "Science of Reading"  # scored, but not a subject area
STAT_FIELDS = ["n_documents", "mean", "sd", "min", "p25", "median", "p75", "max"]


def describe(scores: np.ndarray) -> dict:
    q = np.percentile(scores, [0, 25, 50, 75, 100])
    return {
        "n_documents": len(scores),
        "mean": round(float(scores.mean()), 4),
        "sd": round(float(scores.std(ddof=1)), 4),
        "min": round(float(q[0]), 4),
        "p25": round(float(q[1]), 4),
        "median": round(float(q[2]), 4),
        "p75": round(float(q[3]), 4),
        "max": round(float(q[4]), 4),
    }


def main() -> None:
    P = np.load(EMB / "passages.npy")
    Q = np.load(EMB / "subjects.npy")
    passage_ids = (EMB / "passage_ids.txt").read_text().split()
    subjects = (EMB / "subjects.txt").read_text().strip().split("\n")
    assert P.shape == (len(passage_ids), Q.shape[1]) and Q.shape[0] == len(subjects)
    areas = [j for j, s in enumerate(subjects) if s != SOR]  # the subject areas
    manifest = {r["doc_id"]: r for r in csv.DictReader(MANIFEST.open(encoding="utf-8"))}

    S = P @ Q.T  # Section 5.1
    passage_docs = np.array([pid.rsplit("-", 1)[0] for pid in passage_ids])
    OUT.mkdir(parents=True, exist_ok=True)

    with (OUT / "passage_similarity.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["passage_id", "doc_id", "corpus", "domain", *subjects])
        for pid, doc, row in zip(passage_ids, passage_docs, S):
            corpus, domain = CORPORA[doc[:3]]
            w.writerow([pid, doc, corpus, domain, *(f"{x:.6f}" for x in row)])

    # Document scores: mean over each document's passages.
    doc_ids = sorted(set(passage_docs), key=lambda d: (list(CORPORA).index(d[:3]), d))
    D = np.array([S[passage_docs == d].mean(axis=0) for d in doc_ids])
    n_passages = {d: int((passage_docs == d).sum()) for d in doc_ids}
    prefixes = np.array([d[:3] for d in doc_ids])
    domains = np.array([CORPORA[p][1] for p in prefixes])

    with (OUT / "document_similarity.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["doc_id", "title", "corpus", "domain", "date", "state", "n_passages",
                    *subjects, "top_subject"])
        for d, row in zip(doc_ids, D):
            m = manifest[d]
            corpus, domain = CORPORA[d[:3]]
            w.writerow([d, m["title"], corpus, domain, m["date"], m["state"], n_passages[d],
                        *(f"{x:.6f}" for x in row), subjects[top(row, areas)]])

    corpus_stats: dict[tuple[str, str], dict] = {}
    with (OUT / "corpus_summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["corpus", "domain", "subject", *STAT_FIELDS])
        w.writeheader()
        for pre, (corpus, domain) in CORPORA.items():
            for j, subject in enumerate(subjects):
                stats = describe(D[prefixes == pre, j])
                corpus_stats[(corpus, subject)] = stats
                w.writerow({"corpus": corpus, "domain": domain, "subject": subject, **stats})

    with (OUT / "domain_summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["domain", "subject", *STAT_FIELDS])
        w.writeheader()
        for domain in DOMAINS:
            for j, subject in enumerate(subjects):
                w.writerow({"domain": domain, "subject": subject,
                            **describe(D[domains == domain, j])})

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

    write_report(doc_ids, D, subjects, manifest, n_passages, areas)
    print(f"{len(doc_ids)} documents x {len(subjects)} subjects -> {OUT.relative_to(ROOT)}/, "
          f"{REPORT.name}")


def top(row: np.ndarray, areas: list[int], lowest: bool = False) -> int:
    """Index of the highest (or lowest) scoring subject area."""
    vals = row[areas]
    return areas[int(vals.argmin() if lowest else vals.argmax())]


def write_report(doc_ids, D, subjects, manifest, n_passages, areas) -> None:
    """Report: a matrix of mean similarity (10 definitions x 6 corpora), the chart,
    and the 10 most similar documents for each definition. Every document's scores are in
    data/similarity/document_similarity.csv."""
    prefixes = np.array([d[:3] for d in doc_ids])
    lines = [
        "# Semantic Similarity Report",
        "",
        "How closely each document matches each definition in `subject_definitions.md`: "
        "the 9 subject areas and the science of reading. Only the definition text is "
        "embedded, not the subject name. A document's score for a definition is the mean "
        "cosine similarity of its passages to that definition, so every document counts "
        "once. Each corpus has 50 documents, 300 in all. Every document's scores are in "
        "`data/similarity/document_similarity.csv`. Generated by `src/similarity.py`.",
        "",
    ]
    names = [c for c, _ in CORPORA.values()]
    lines += ["## Mean Similarity by Corpus", "",
              "Mean over each corpus's 50 documents of each document's similarity to "
              "the definition.", "",
              "| Definition | " + " | ".join(names) + " |",
              "|---|" + "---:|" * len(names)]
    for j, subject in enumerate(subjects):
        cells = [f"{D[prefixes == pre, j].mean():.3f}" for pre in CORPORA]
        lines.append(f"| {subject} | " + " | ".join(cells) + " |")
    lines.append("")

    lines += ["## Chart: Mean Similarity to Each Definition", "",
              "![Mean similarity to each definition, by corpus]"
              "(data/similarity/similarity_by_definition.png)", "",
              "One chart per definition, one dot per corpus. Made by "
              "`src/plot_similarity.py`.", ""]

    for j in range(len(subjects)):
        top10 = sorted(range(len(doc_ids)), key=lambda i: (-D[i, j], doc_ids[i]))[:10]
        lines += [f"## {subjects[j]}: Top 10 Documents", "",
                  "| Rank | Document | Corpus | Title | Similarity |",
                  "|---:|---|---|---|---:|"]
        for rank, i in enumerate(top10, 1):
            d = doc_ids[i]
            title = manifest[d]["title"].replace("|", "/")
            lines.append(f"| {rank} | {d} | {CORPORA[d[:3]][0]} | {title} | {D[i, j]:.3f} |")
        lines.append("")
    REPORT.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
