"""Passage segmentation (README Section 3.2).

Splits each data/text/<doc_id>.txt into sequential, non-overlapping passages of
whole sentences, up to 250 content tokens each (BAAI/bge-small-en-v1.5 tokenizer,
special tokens not counted). A sentence longer than 250 tokens is split into
250-token pieces. Writes data/passages.csv.

Usage:
    uv run src/segment.py
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

import pysbd
from transformers import AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
MANIFEST = DATA / "manifest.csv"
TEXT_DIR = DATA / "text"
PASSAGES = DATA / "passages.csv"

MODEL = "BAAI/bge-small-en-v1.5"
MAX_TOKENS = 250

FIELDS = ["passage_id", "doc_id", "corpus", "sequence", "start_char", "end_char",
          "token_count", "text"]

PARAGRAPH = re.compile(r"[^\n]+(?:\n(?!\n)[^\n]+)*")


def sentence_spans(text: str, segmenter: pysbd.Segmenter) -> list[tuple[int, int]]:
    """(start, end) character spans of sentences, paragraph by paragraph."""
    spans = []
    for para in PARAGRAPH.finditer(text):
        cursor = para.start()
        for sent in segmenter.segment(para.group()):
            sent = sent.strip()
            if not sent:
                continue
            start = text.find(sent, cursor, para.end())
            if start < 0:  # segmenter altered the text; fall back to the whole rest
                spans.append((cursor, para.end()))
                cursor = para.end()
                break
            spans.append((start, start + len(sent)))
            cursor = start + len(sent)
    return spans


def segment(text: str, tokenizer, segmenter) -> list[tuple[int, int, int]]:
    """(start, end, token_count) of each passage."""
    spans = sentence_spans(text, segmenter)
    sentences = [text[s:e] for s, e in spans]
    enc = tokenizer(sentences, add_special_tokens=False, return_offsets_mapping=True)

    passages: list[tuple[int, int, int]] = []
    cur_start = cur_end = None
    cur_tokens = 0

    def flush():
        nonlocal cur_start, cur_end, cur_tokens
        if cur_start is not None:
            passages.append((cur_start, cur_end, cur_tokens))
        cur_start = cur_end = None
        cur_tokens = 0

    for (s, e), ids, offsets in zip(spans, enc["input_ids"], enc["offset_mapping"]):
        n = len(ids)
        if n == 0:
            continue
        if n > MAX_TOKENS:
            flush()
            for i in range(0, n, MAX_TOKENS):
                piece = offsets[i:i + MAX_TOKENS]
                passages.append((s + piece[0][0], s + piece[-1][1], len(piece)))
            continue
        if cur_tokens + n > MAX_TOKENS:
            flush()
        if cur_start is None:
            cur_start = s
        cur_end = e
        cur_tokens += n
    flush()
    return passages


def main() -> None:
    tokenizer = AutoTokenizer.from_pretrained(MODEL)
    segmenter = pysbd.Segmenter(language="en", clean=False)
    rows = list(csv.DictReader(MANIFEST.open(encoding="utf-8")))

    total = 0
    with PASSAGES.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            doc_id = r["doc_id"]
            text = (TEXT_DIR / f"{doc_id}.txt").read_text(encoding="utf-8")
            passages = segment(text, tokenizer, segmenter)
            for seq, (s, e, n) in enumerate(passages, 1):
                w.writerow({
                    "passage_id": f"{doc_id}-{seq:05d}", "doc_id": doc_id,
                    "corpus": r["corpus"], "sequence": seq, "start_char": s,
                    "end_char": e, "token_count": n, "text": text[s:e],
                })
            total += len(passages)
            print(f"{doc_id}: {len(passages)} passages", flush=True)
    print(f"{total} passages -> {PASSAGES.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
