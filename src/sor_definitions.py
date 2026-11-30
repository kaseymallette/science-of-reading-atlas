"""How "science of reading" is defined (README Section 6).

1. Finds every mention of "science of reading" in data/text/ and extracts the
   sentence it appears in.
2. Flags a mention as a definition when the phrase is the subject of a defining
   verb ("means", "refers to", "is defined as", "is a/an/the/not ..."), is followed
   by an appositive (", which is ...", "— a body of research ..."), or is preceded
   by "define(s)/describe(s) ... as" or "known as / referred to as". A definition
   ending in a colon keeps the list that follows.
3. Maps each definition two ways:
   - named terms: which of the 9 subject areas, and which framing terms, the
     definition's text names (TERMS below);
   - similarity: cosine similarity of the definition to each of the 9 subject-area
     definitions, with the same model and subject embeddings as Section 5.
   Each document's map is the mean over its definitions (similarity) or whether any
   of its definitions names the term (named terms), so every document counts once.

Outputs (data/sor/):
    mentions.csv            every mention: document, offset, sentence, definition flag
                            (contains document text; gitignored)
    definitions_report.md   every definition, quoted, grouped by corpus (gitignored)
    document_summary.csv    per document: mention counts, terms named, similarity
    corpus_summary.csv      per corpus: documents mentioning and defining it, share
                            of defining documents naming each term, mean similarity

Usage:
    uv run src/sor_definitions.py
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

import numpy as np
import pysbd
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
TEXT_DIR = DATA / "text"
EMB = DATA / "embeddings"
OUT = DATA / "sor"
MODEL = "BAAI/bge-small-en-v1.5"

CORPORA = {
    "SCH": "Scholarly research",
    "SCC": "Scholarly commentary",
    "LEG": "State legislation",
    "LIT": "State literacy",
    "PRS": "Trade press",
    "PNP": "Nonprofit newsrooms",
}

PHRASE = re.compile(r"science[\s-]+of[\s-]+reading", re.I)
PARAGRAPH = re.compile(r"[^\n]+(?:\n(?!\n)[^\n]+)*")
Q = r"[\"'“”‘’�]?"
# Quote marks and a parenthetical abbreviation after the phrase: "(SoR)".
LEAD = r"^[\"'“”‘’\ufffd]?\s*(?:\([^)]*\)\s*)?[\"'“”‘’\ufffd]?\s*"
# Verb definitions: "means", "refers to", "is a ...", "has been defined by X as".
DEF_VERB = re.compile(
    LEAD + r"[,:–—-]?\s*(?:"
    r"means|shall mean|has the meaning|refers to|"
    r"(?:,?\s*and it )?(?:has been|is|are|was) (?:often |sometimes |\w+ly )?(?:defined|described)\b|"
    r"is the term|is a term|describes|encompasses|is understood as|"
    r"(?:is|are) (?:not )?(?:a|an|the|not|defined|grounded|based|rooted|built|"
    r"comprised|composed|made up|informed|derived)\b)",
    re.I)
# Appositives: "science of reading, which is ...", "science of reading—the body ...".
DEF_APPOSITIVE = re.compile(
    LEAD + r"[,–—:]\s*[\"'“”‘’]?\s*(?:"
    r"(?:which|that) (?:is|refers to|describes)\b|"
    r"referring to|referencing|meaning\b|"
    r"(?:a|an|the) (?:[\w-]+ ){0,3}(?:body|collection|compilation|corpus|term|set)\b)",
    re.I)
DEF_BEFORE = re.compile(
    rf"(?:defin(?:e|es|ed|ing)|describ(?:e|es|ed|ing))\s+(?:the\s+(?:term\s+)?)?{Q}$",
    re.I)
DEF_BEFORE_AS = re.compile(r"\bas\b", re.I)
# "... collectively known as the science of reading": the definition precedes it.
KNOWN_AS = re.compile(
    rf"(?:known|referred to|called|termed|labeled)\s+as\s+(?:the\s+)?{Q}$", re.I)
# "... what's become known as the science of reading" names it without describing it.
WHAT_KNOWN = re.compile(r"\bwhat(?:'s|’s| is| has| came| had)?\s+(?:\w+\s+){0,3}$", re.I)
# Words that make the phrase an object rather than the thing being defined
# ("instruction aligned to the science of reading is ...").
OBJECT_WORDS = {
    "of", "to", "in", "within", "with", "on", "about", "from", "for", "by", "into",
    "than", "regarding", "teaching", "teach", "heed", "use", "understand",
    "aligned", "grounded", "included", "include", "rooted", "antithetical", "embrace",
    "around",
}

# Terms checked in each definition. Subject areas follow the 9 subjects; framing
# terms are other recurring descriptions of what the science of reading is.
TERMS = {
    "Phonemic Awareness": r"phonemic awareness|phonological awareness|phonemes?\b",
    "Phonics": r"phonics|decod\w*|letter[- ]sound|sound[- ]symbol|word recognition",
    "Fluency": r"fluen\w*",
    "Vocabulary": r"vocabular\w*",
    "Reading Comprehension": r"comprehen\w*",
    "Oral Language": r"oral language|spoken language|language comprehension|"
                     r"listening|speaking",
    "Assessment": r"assess\w*|screen\w*|progress monitoring|diagnos\w*",
    "Motivation and Engagement": r"motivat\w*|engag\w*",
    "Writing and Spelling": r"writ(?:e|es|ing|ten)\b|spell\w*|encod\w*",
    "body of research": r"body of (?:\w+ )*?(?:research|evidence|knowledge)",
    "evidence-based": r"evidence[- ]based|scientifically[- ]based|research[- ]based",
    "interdisciplinary": r"interdisciplinary|multidisciplinary|multiple disciplines|"
                         r"many disciplines",
    "brain and cognitive science": r"brain|neuroscien\w*|cogniti\w*",
    "explicit and systematic": r"explicit\w*|systematic\w*",
    "structured literacy": r"structured literacy",
    "simple view of reading": r"simple view",
    "reading rope": r"\brope\b",
    "three-cueing": r"cueing|three[- ]cue|\bMSV\b",
    "not a program": r"not (?:a|an) (?:\w+ )?(?:program|curriculum|approach|method)",
}
TERM_RE = {name: re.compile(p, re.I) for name, p in TERMS.items()}


def sentences_with_phrase(text: str, segmenter) -> list[tuple[int, str, str]]:
    """(offset, sentence, following text) for every sentence mentioning the phrase."""
    out = []
    for para in PARAGRAPH.finditer(text):
        if not PHRASE.search(para.group()):
            continue
        cursor = para.start()
        for sent in segmenter.segment(para.group()):
            sent = sent.strip()
            if not sent:
                continue
            start = text.find(sent, cursor, para.end())
            if start < 0:
                start = cursor
            cursor = start + len(sent)
            for _ in PHRASE.finditer(sent):
                out.append((start, sent, text[cursor:cursor + 1500]))
    return out


def is_subject(before: str) -> bool:
    """The phrase is not the object of a preposition or verb."""
    words = re.findall(r"[A-Za-z]+", before.lower())
    while words and words[-1] in {"the", "term", "a"}:
        words.pop()
    return not words or words[-1] not in OBJECT_WORDS


def is_definition(sentence: str) -> bool:
    for m in PHRASE.finditer(sentence):
        before, after = sentence[:m.start()], sentence[m.end():]
        if DEF_VERB.match(after) and is_subject(before):
            return True
        if DEF_APPOSITIVE.match(after):
            return True
        if DEF_BEFORE.search(before) and DEF_BEFORE_AS.search(after[:80]):
            return True
        k = KNOWN_AS.search(before)
        if k and not WHAT_KNOWN.search(before[:k.start()]):
            return True
    return False


def with_list(sentence: str, following: str) -> str:
    """A definition ending in a colon keeps the list that follows it."""
    if not sentence.rstrip().endswith((":", "—", ";")):
        return sentence
    tail = following.lstrip()
    end = max(tail.rfind(". "), tail.rfind(".\n"))
    tail = tail[:end + 1] if end > 0 else tail
    return " ".join((sentence + " " + tail).split())


def main() -> None:
    segmenter = pysbd.Segmenter(language="en", clean=False)
    subjects = (EMB / "subjects.txt").read_text().strip().split("\n")
    Qm = np.load(EMB / "subjects.npy")
    doc_ids = sorted((p.stem for p in TEXT_DIR.glob("*.txt")),
                     key=lambda d: (list(CORPORA).index(d[:3]), d))
    assert len(doc_ids) == 300

    mentions = []  # (doc_id, offset, sentence, definition text or "")
    words = {}
    for d in doc_ids:
        text = (TEXT_DIR / f"{d}.txt").read_text(encoding="utf-8")
        words[d] = len(text.split())
        seen = set()
        for offset, sent, following in sentences_with_phrase(text, segmenter):
            if (offset, sent) in seen:  # one row per sentence
                continue
            seen.add((offset, sent))
            definition = with_list(sent, following) if is_definition(sent) else ""
            mentions.append((d, offset, sent, definition))

    defs = [m for m in mentions if m[3]]
    model = SentenceTransformer(MODEL, device="cpu")
    E = model.encode([m[3] for m in defs], batch_size=64, normalize_embeddings=True,
                     convert_to_numpy=True, show_progress_bar=True)
    S = E @ Qm.T
    named = np.array([[bool(TERM_RE[t].search(m[3])) for t in TERMS] for m in defs])

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "mentions.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["doc_id", "corpus", "offset", "is_definition", "sentence", "definition"])
        for d, off, sent, definition in mentions:
            w.writerow([d, CORPORA[d[:3]], off, int(bool(definition)), sent, definition])

    # Per document.
    def_docs = np.array([m[0] for m in defs])
    doc_rows = []
    for d in doc_ids:
        n_mentions = sum(1 for m in mentions if m[0] == d)
        idx = def_docs == d
        row = {"doc_id": d, "corpus": CORPORA[d[:3]], "words": words[d],
               "mentions": n_mentions,
               "mentions_per_10k_words": round(n_mentions / words[d] * 1e4, 2),
               "definitions": int(idx.sum())}
        for j, t in enumerate(TERMS):
            row[f"names: {t}"] = int(named[idx, j].any()) if idx.any() else ""
        for j, s in enumerate(subjects):
            row[f"similarity: {s}"] = round(float(S[idx, j].mean()), 4) if idx.any() else ""
        doc_rows.append(row)
    with (OUT / "document_summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(doc_rows[0]))
        w.writeheader()
        w.writerows(doc_rows)

    # Per corpus: each document counts once.
    corpus_rows = []
    for pre, corpus in CORPORA.items():
        rows = [r for r in doc_rows if r["doc_id"].startswith(pre)]
        defining = [r for r in rows if r["definitions"]]
        row = {"corpus": corpus, "documents": len(rows),
               "documents_mentioning": sum(1 for r in rows if r["mentions"]),
               "documents_defining": len(defining),
               "median_mentions_per_10k_words": round(float(np.median(
                   [r["mentions_per_10k_words"] for r in rows if r["mentions"]] or [0])), 2)}
        for t in TERMS:
            row[f"share naming: {t}"] = (round(np.mean([r[f"names: {t}"] for r in defining]), 3)
                                         if defining else "")
        for s in subjects:
            row[f"mean similarity: {s}"] = (round(float(np.mean(
                [r[f"similarity: {s}"] for r in defining])), 4) if defining else "")
        corpus_rows.append(row)
    with (OUT / "corpus_summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(corpus_rows[0]))
        w.writeheader()
        w.writerows(corpus_rows)

    write_report(defs, named, corpus_rows)
    print(f"{len(mentions)} mentions, {len(defs)} definitions in "
          f"{len(set(def_docs))} documents -> {OUT.relative_to(ROOT)}/")


def write_report(defs, named, corpus_rows) -> None:
    terms = list(TERMS)
    lines = ["# How \"Science of Reading\" Is Defined", "",
             "Every sentence that defines the science of reading, quoted, with the terms "
             "it names. Generated by `src/sor_definitions.py`.", ""]
    lines += ["## Summary", "",
              "| Corpus | Documents mentioning | Documents defining |",
              "|---|---:|---:|"]
    for r in corpus_rows:
        lines.append(f"| {r['corpus']} | {r['documents_mentioning']} | {r['documents_defining']} |")
    lines += ["", "Share of defining documents whose definitions name each term:", "",
              "| Term | " + " | ".join(r["corpus"] for r in corpus_rows) + " |",
              "|---|" + "---:|" * len(corpus_rows)]
    for t in terms:
        lines.append(f"| {t} | " + " | ".join(
            f"{r[f'share naming: {t}']:.2f}" if r["documents_defining"] else "–"
            for r in corpus_rows) + " |")
    lines.append("")
    for pre, corpus in CORPORA.items():
        lines += [f"## {corpus} (`{pre}`)", ""]
        current = None
        for (d, off, sent, definition), flags in zip(defs, named):
            if not d.startswith(pre):
                continue
            if d != current:
                lines += [f"### {d}", ""]
                current = d
            names = ", ".join(t for t, f in zip(terms, flags) if f) or "none"
            lines += [f"> {definition}", "", f"Names: {names}", ""]
    (OUT / "definitions_report.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
