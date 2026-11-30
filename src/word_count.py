"""Word count: how many times each document uses each of the 10 terms.

The 10 terms are the 9 subject areas plus the science of reading. Each term counts any
of its forms listed in FORMS. Matching is case-insensitive (except SoR/SOR, which must
be capitalized), and a hyphen or line break between words counts as a space.

Within one term, each spot in the text counts once: "reading comprehension" counts 1
for Reading Comprehension, not 2. Across terms, a spot counts toward every term it
matches: "listening comprehension" also counts for Reading Comprehension, and
"oral reading fluency measures" counts for both Fluency and Assessment.

Counts come from the extracted texts in data/text/ (bibliographies removed). A
document that never uses a term gets 0.

Outputs:
    word_count_report.md                 corpus totals and the top 10 documents per term
    data/word_count/document_counts.csv  one row per document, one count per term
    data/word_count/corpus_counts.csv    one row per term and corpus: uses, documents
                                         using the term, and percentage of documents

Usage:
    uv run src/word_count.py
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
TEXT = DATA / "text"
OUT = DATA / "word_count"
REPORT = ROOT / "word_count_report.md"
CORPORA = {
    "SCH": "Scholarly research",
    "SCC": "Scholarly commentary",
    "LEG": "State legislation",
    "LIT": "State literacy",
    "PRS": "Trade press",
    "PNP": "Nonprofit newsrooms",
}

# Forms agreed with the authors. Words inside a form are joined by spaces here;
# SEP below lets a space, hyphen, or line break stand between them.
FORMS: dict[str, list[str]] = {
    "Phonemic/Phonological Awareness": [
        "phonemic awareness", "phoneme awareness", "phonological awareness"],
    "Phonics and Decoding": [
        "phonics", "phonic", "phonics based",
        "decode", "decodes", "decoded", "decoding", "decoder", "decoders",
        "decodable", "decodability"],
    "Fluency": ["fluency", "fluent", "fluently", "dysfluent"],
    "Vocabulary": [
        "vocabulary", "vocabularies", "word meaning", "word meanings",
        "morphology", "morphological", "morpheme", "morphemes"],
    "Reading Comprehension": [
        "reading comprehension", "listening comprehension",
        "comprehension", "comprehend", "comprehending"],
    "Oral Language": ["oral language", "spoken language", "speaking and listening"],
    "Assessment": [
        "assessment", "assessments", "assess", "assessing",
        "universal screening", "screening", "screener", "screeners",
        "diagnostic assessment", "progress monitoring", "outcome assessment",
        "benchmark assessment", "formative assessment", "summative assessment",
        "standardized test", "standardized tests", "norm referenced", "criterion referenced",
        "curriculum based measurement", "curriculum based measurements",
        "informal reading inventory", "informal reading inventories",
        "running record", "running records", "miscue analysis",
        "oral reading fluency measure", "oral reading fluency measures",
        "words correct per minute", "state assessment", "state assessments",
        "high stakes testing", "high stakes test", "high stakes tests",
        "dyslexia screening", "response to intervention",
        "multi tiered system of support", "multi tiered systems of support",
        "multi tiered system of supports", "multi tiered systems of supports"],
    "Motivation and Engagement": [
        "reading engagement", "engaged reading", "engaged reader", "engaged readers",
        "reading motivation", "motivated reader", "motivated readers", "motivation to read"],
    "Writing and Spelling": [
        "reading and writing", "writing and reading", "writing instruction",
        "instruction in writing",
        "spelling", "spell", "encode", "encodes", "encoded", "encoding",
        "orthography", "orthographic"],
    "Science of Reading": ["science of reading"],
}
# Abbreviations, matched with their capitalization.
ABBREVIATIONS: dict[str, list[str]] = {
    "Assessment": ["CBM", "IRI", "RtI", "RTI", "MTSS"],
    "Science of Reading": ["SoR", "SOR"],
}
SEP = r"[\s\-‐‑–]+"


def pattern(term: str) -> re.Pattern:
    """One regex per term. Forms are tried longest first, and findall does not
    overlap, so each spot counts once within the term."""
    forms = sorted(FORMS[term], key=len, reverse=True)
    words = "|".join(SEP.join(re.escape(w) for w in f.split()) for f in forms)
    body = rf"(?i:\b(?:{words})\b)"
    if term in ABBREVIATIONS:
        body += "|" + "|".join(rf"\b{re.escape(a)}\b" for a in ABBREVIATIONS[term])
    return re.compile(body)


def main() -> None:
    csv.field_size_limit(10**9)
    manifest = {r["doc_id"]: r for r in csv.DictReader(
        (DATA / "manifest.csv").open(encoding="utf-8"))}
    terms = list(FORMS)
    patterns = {t: pattern(t) for t in terms}

    files = sorted(TEXT.glob("*.txt"), key=lambda f: (list(CORPORA).index(f.stem[:3]), f.stem))
    assert len(files) == 300, f"expected 300 texts, found {len(files)}"
    rows = []
    for f in files:
        text = f.read_text(encoding="utf-8")
        counts = [len(patterns[t].findall(text)) for t in terms]
        rows.append({"doc_id": f.stem, "corpus": f.stem[:3],
                     "words": len(text.split()), "counts": counts})

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "document_counts.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["doc_id", "corpus", "words", *terms])
        for r in rows:
            w.writerow([r["doc_id"], CORPORA[r["corpus"]], r["words"], *r["counts"]])

    # Summary: one row per term and corpus (plus all corpora): raw uses, documents
    # using the term at least once, and that number as a percentage of the corpus.
    groups = {CORPORA[pre]: [r for r in rows if r["corpus"] == pre] for pre in CORPORA}
    groups["All corpora"] = rows
    with (OUT / "corpus_counts.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["term", "corpus", "uses", "documents_using", "documents",
                    "percent_documents_using"])
        for j, term in enumerate(terms):
            for name, rs in groups.items():
                using = sum(1 for r in rs if r["counts"][j])
                w.writerow([term, name, sum(r["counts"][j] for r in rs), using, len(rs),
                            round(100 * using / len(rs), 1)])

    lines = [
        "# Word Count Report",
        "",
        "How many times each document uses each term: the 9 subject areas and the science "
        "of reading. Each term counts all of its agreed forms (listed at the end). A document "
        "that never uses a term gets 0. Each corpus has 50 documents, 300 in all. Every "
        "document's counts are in `data/word_count/document_counts.csv`, and each corpus's "
        "totals are in `data/word_count/corpus_counts.csv`. Generated by `src/word_count.py`.",
        "",
    ]

    def ranking(rs: list[dict]) -> list[int]:
        """Term indices ordered by the share of documents using the term, highest
        first; ties broken by total uses."""
        return sorted(range(len(terms)),
                      key=lambda j: (-sum(1 for r in rs if r["counts"][j]),
                                     -sum(r["counts"][j] for r in rs), terms[j]))

    def stats(rs: list[dict], j: int) -> tuple[int, str]:
        using = sum(1 for r in rs if r["counts"][j])
        return (sum(r["counts"][j] for r in rs),
                f"{using} of {len(rs)} ({100 * using / len(rs):.0f}%)")

    # All corpora: the 10 terms ranked by total uses.
    order_all = ranking(rows)
    lines += ["## All Corpora: Terms Ranked by Documents Using Them", "",
              "| Rank | Term | Uses | Documents using it |",
              "|---:|---|---:|---:|"]
    for rank, j in enumerate(order_all, 1):
        uses, docs = stats(rows, j)
        lines.append(f"| {rank} | {terms[j]} | {uses:,} | {docs} |")
    lines.append("")

    # Each corpus: the 10 terms ranked by total uses.
    for name in CORPORA.values():
        rs = groups[name]
        lines += [f"## {name}: Terms Ranked by Documents Using Them", "",
                  "| Rank | Term | Uses | Documents using it |",
                  "|---:|---|---:|---:|"]
        for rank, j in enumerate(ranking(rs), 1):
            uses, docs = stats(rs, j)
            lines.append(f"| {rank} | {terms[j]} | {uses:,} | {docs} |")
        lines.append("")

    # Chart of the share of documents using each term (src/plot_word_count.py).
    lines += ["## Chart: Share of Documents Using Each Term", "",
              "![Share of documents that use each term, by corpus]"
              "(data/word_count/documents_by_term.png)", "",
              "One chart per term, one bar per corpus. Made by `src/plot_word_count.py`.", ""]

    # Top 10 documents for each term, by raw count (ties broken by document ID).
    # Every document's counts are in data/word_count/document_counts.csv.
    for j, term in enumerate(terms):
        top = sorted(rows, key=lambda r: (-r["counts"][j], r["doc_id"]))[:10]
        lines += [f"## {term}: Top 10 Documents", "",
                  "| Rank | Document | Corpus | Title | Uses |",
                  "|---:|---|---|---|---:|"]
        for rank, r in enumerate(top, 1):
            title = manifest[r["doc_id"]]["title"].replace("|", "/")
            lines.append(f"| {rank} | {r['doc_id']} | {CORPORA[r['corpus']]} | {title} | "
                         f"{r['counts'][j]:,} |")
        lines.append("")

    lines += ["## Forms Counted", "",
              "Case-insensitive; a space, hyphen, or line break may stand between words. "
              "Abbreviations must match their capitalization.", "",
              "| Term | Forms |", "|---|---|"]
    for t in terms:
        forms = ", ".join(FORMS[t] + ABBREVIATIONS.get(t, []))
        lines.append(f"| {t} | {forms} |")
    lines.append("")
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print(f"{len(rows)} documents x {len(terms)} terms -> {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
