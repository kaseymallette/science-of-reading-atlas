"""Text extraction (README Section 3.1).

Reads data/manifest.csv, extracts the substantive text of each raw file, and writes
data/text/<doc_id>.txt plus data/text_extraction.csv (one row of stats per document).

PDF  -> PyMuPDF: text blocks per page; repeated running headers/footers and
        number-only lines (page and line numbers) are removed; scholarly articles
        have their reference list removed (appendices after it are kept).
HTML -> Trafilatura: main article text (navigation, ads and boilerplate removed);
        paragraphs that recur in 3+ documents of a corpus (newsletter sign-ups,
        republishing notices) are also removed.

Usage:
    uv run src/extract_text.py
"""

from __future__ import annotations

import csv
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

import pymupdf
import trafilatura

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
MANIFEST = DATA / "manifest.csv"
TEXT_DIR = DATA / "text"
STATS = DATA / "text_extraction.csv"

STAT_FIELDS = [
    "doc_id", "corpus", "format", "pages", "chars", "repeated_blocks_removed",
    "number_lines_removed", "bibliography_cut_chars",
]

NUMBER_LINE = re.compile(r"^\s*(page\s*)?[\divxlc]{1,4}(\s*(of|/)\s*\d+)?\s*$", re.I)
_BIB_WORDS = (r"references|references cited|works cited|literature cited|bibliography|"
              r"reference list")
# A heading alone in its block, or merged with the first entry ("REFERENCES Adams, M. J.").
BIB_HEADING = re.compile(rf"^\s*(\d+\.?\s*)?({_BIB_WORDS})\s*:?\s*$", re.I)
BIB_HEADING_MERGED = re.compile(
    rf"^\s*(\d+\.?\s*)?({_BIB_WORDS.upper()}|{_BIB_WORDS.title()}|"
    rf"{_BIB_WORDS.title().replace(' Cited', ' cited').replace(' List', ' list')})\s+(?=[A-Z0-9\[]|marked\b)"
)
# A reference-list entry: "Surname, I." near the start and a year in parentheses.
CITATION = re.compile(r"^[A-Z][\w'’\-]+(?: [A-Z][\w'’\-]+)*, (?:[A-Z]\.|[A-Z][a-z]+).{0,200}?\((?:19|20)\d\d")
SCHOLARLY_PREFIXES = ("SCH", "SCC")
CONTINUES = re.compile(r"^[a-z(]")
SENTENCE_END = re.compile(r"[.!?:;\"”’)\]]\s*$")
# Web boilerplate: a paragraph repeated in at least this many documents of a corpus.
BOILERPLATE_MIN_DOCS = 3
# Web boilerplate that varies by bureau or partner outlet.
WEB_BOILERPLATE = re.compile(
    r"^(sign up for .{0,80}newsletter|related:?$|related stories:?$|.{0,80} is part of states newsroom)",
    re.I,
)


def norm_key(text: str) -> str:
    """Key for detecting a block repeated across pages (digits ignored)."""
    return re.sub(r"\s+", " ", re.sub(r"\d+", "#", text.lower())).strip()


def clean(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"[\u00ad\u200b\u200c\u200d\u2060\ufeff]", "", text)
    text = re.sub(r"[ \t\u00a0]+", " ", text)
    return text.strip()


# Reference-list markers: a "(2019)." / "(2019, May 3)." year, or a DOI or URL.
REF_MARK = re.compile(r"\((?:19|20)\d\d[a-z]?(?:, [^)]{1,25})?\)(?:\.| [A-Z])|doi\.org/|doi:|https?://")
APPENDIX = re.compile(r"^\s*(appendix|appendices|supplement(al|ary)? material)\b", re.I)


NUMBERED_REF = re.compile(r"^\[?\d{1,3}[\].]?\s+[A-Z][\w'’\-]+,? .{0,300}?\b(?:19|20)\d\d[a-z]?[,;.)]")


def is_ref(p: str) -> bool:
    return bool(CITATION.match(p) or NUMBERED_REF.match(p) or REF_MARK.search(p))


def find_bibliography(paragraphs: list[str]) -> tuple[int, int] | None:
    """(start, end) paragraph span of the reference list, or None.

    Start: the first bibliography heading after the first 25% of the text; failing
    that, the start of the final run of reference-like paragraphs (at least 8, and
    at least half of the paragraphs in the run). End: the last reference-like
    paragraph before an appendix heading or a long paragraph of prose."""
    total = sum(len(p) for p in paragraphs)
    refs = [is_ref(p) for p in paragraphs]
    start = None
    seen = 0
    for i, p in enumerate(paragraphs):
        if seen > total * 0.25 and (BIB_HEADING.match(p) or BIB_HEADING_MERGED.match(p)):
            start = i
            break
        seen += len(p)
    if start is None:
        last = max((i for i, r in enumerate(refs) if r), default=None)
        if last is None:
            return None
        # Walk back from the last reference-like paragraph to the first long prose one.
        count = 0
        for i in range(last, -1, -1):
            if not refs[i] and len(paragraphs[i]) > 400:
                break
            count += refs[i]
            if refs[i]:
                start = i
        if start is None or count < 8 or sum(len(p) for p in paragraphs[:start]) < total * 0.25:
            return None
    end = start
    for j in range(start + 1, len(paragraphs)):
        p = paragraphs[j]
        if APPENDIX.match(p) or (len(p) > 400 and not refs[j]):
            break
        if refs[j] or len(p) < 300:
            end = j
    while end > start and not refs[end]:
        end -= 1
    return start, end


def find_trailing_refs(paragraphs: list[str]) -> tuple[int, int] | None:
    """Span of reference entries left at the end of the text (two-column PDFs can
    place part of the reference list after the tables or the conclusion): walking
    back from the end over reference-like or short paragraphs, the span from the
    first to the last reference-like one, if it holds at least 3."""
    first = last = None
    count = 0
    for i in range(len(paragraphs) - 1, -1, -1):
        p = paragraphs[i]
        if is_ref(p):
            count += 1
            first = i
            if last is None:
                last = i
        elif len(p) >= 200 or APPENDIX.match(p):
            break
    if count >= 3:
        return first, last
    return None


def extract_pdf(path: Path, scholarly: bool) -> tuple[str, dict]:
    doc = pymupdf.open(path)
    flags = pymupdf.TEXT_DEHYPHENATE | pymupdf.TEXT_PRESERVE_WHITESPACE
    pages: list[list[str]] = []
    for page in doc:
        blocks = page.get_text("blocks", flags=flags)
        texts = [clean(b[4]) for b in blocks if b[6] == 0]  # 0 = text block
        pages.append([t for t in texts if t])
    n_pages = len(pages)

    # Running headers/footers and download watermarks: short blocks that recur
    # (ignoring digits) on at least 3 pages and 25% of pages.
    edge_counts: Counter[str] = Counter()
    for blocks in pages:
        edge_counts.update({norm_key(b) for b in blocks if len(b) < 400})
    threshold = max(3, 0.25 * n_pages)
    repeated = {k for k, c in edge_counts.items() if c >= threshold}

    removed_repeated = removed_numbers = 0
    paragraphs: list[str] = []
    for blocks in pages:
        for i, b in enumerate(blocks):
            if len(b) < 400 and norm_key(b) in repeated:
                removed_repeated += 1
                continue
            lines = []
            for line in b.splitlines():
                if NUMBER_LINE.match(line):
                    removed_numbers += 1
                    continue
                lines.append(line.strip())
            para = " ".join(l for l in lines if l)
            if not para:
                continue
            # A block that continues a sentence (previous block has no closing
            # punctuation and this one starts lowercase) is joined to it.
            if paragraphs and CONTINUES.match(para) and not SENTENCE_END.search(paragraphs[-1]):
                paragraphs[-1] += " " + para
            else:
                paragraphs.append(para)

    bib_cut = 0
    if scholarly:
        span = find_bibliography(paragraphs)
        if span is not None:
            start, end = span
            bib_cut = sum(len(p) for p in paragraphs[start:end + 1])
            paragraphs = paragraphs[:start] + paragraphs[end + 1:]
        tail = find_trailing_refs(paragraphs)
        if tail is not None:
            start, end = tail
            bib_cut += sum(len(p) for p in paragraphs[start:end + 1])
            paragraphs = paragraphs[:start] + paragraphs[end + 1:]

    text = "\n\n".join(paragraphs)
    return text, {
        "pages": n_pages,
        "repeated_blocks_removed": removed_repeated,
        "number_lines_removed": removed_numbers,
        "bibliography_cut_chars": bib_cut,
    }


def extract_html(path: Path) -> tuple[str, dict]:
    html = path.read_text(encoding="utf-8", errors="replace")
    text = trafilatura.extract(
        html, include_comments=False, include_tables=True, include_links=False,
        include_images=False, deduplicate=True,
    ) or ""
    paragraphs = [clean(p) for p in text.split("\n")]
    text = "\n\n".join(p for p in paragraphs if p)
    return text, {"pages": "", "repeated_blocks_removed": "", "number_lines_removed": "",
                  "bibliography_cut_chars": ""}


def main(ids: list[str]) -> None:
    rows = list(csv.DictReader(MANIFEST.open(encoding="utf-8")))
    if ids:
        rows = [r for r in rows if r["doc_id"] in ids]
    TEXT_DIR.mkdir(parents=True, exist_ok=True)

    if ids:
        raise SystemExit("Run on all documents: boilerplate removal compares documents.")
    existing: dict[str, dict] = {}

    texts: dict[str, str] = {}
    for r in rows:
        path = ROOT / r["file"]
        fmt = path.suffix.lower().lstrip(".")
        if fmt == "pdf":
            text, stats = extract_pdf(path, r["doc_id"].startswith(SCHOLARLY_PREFIXES))
        elif fmt in {"html", "htm"}:
            text, stats = extract_html(path)
        else:
            raise SystemExit(f"{r['doc_id']}: unsupported format {fmt}")
        texts[r["doc_id"]] = text
        existing[r["doc_id"]] = {"doc_id": r["doc_id"], "corpus": r["corpus"], "format": fmt,
                                 **stats}

    # Remove web boilerplate (newsletter sign-ups, bylines, republishing notices):
    # HTML paragraphs that recur in several documents of the same corpus.
    html_counts: Counter[tuple[str, str]] = Counter()
    for doc_id, text in texts.items():
        if existing[doc_id]["format"] in {"html", "htm"}:
            corpus = existing[doc_id]["corpus"]
            html_counts.update({(corpus, norm_key(p)) for p in text.split("\n\n")})
    for doc_id, text in texts.items():
        stats = existing[doc_id]
        if stats["format"] in {"html", "htm"}:
            paras = text.split("\n\n")
            kept = [p for p in paras
                    if html_counts[(stats["corpus"], norm_key(p))] < BOILERPLATE_MIN_DOCS
                    and not WEB_BOILERPLATE.match(p)]
            stats["repeated_blocks_removed"] = len(paras) - len(kept)
            text = "\n\n".join(kept)
        stats["chars"] = len(text)
        (TEXT_DIR / f"{doc_id}.txt").write_text(text + "\n", encoding="utf-8")
        print(f"{doc_id}: {stats['format']} {len(text):,} chars")

    with STATS.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=STAT_FIELDS)
        w.writeheader()
        for doc_id in sorted(existing):
            w.writerow(existing[doc_id])


if __name__ == "__main__":
    main(sys.argv[1:])
