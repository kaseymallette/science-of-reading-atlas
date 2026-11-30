"""Count occurrences of "science of reading" in the scholarly research corpus (SCH).

Counts every occurrence, case-insensitive, with spaces, hyphens, or line breaks
between the words, in each extracted text data/text/SCH-*.txt (Section 3.1:
bibliographies removed). Prints one line per document and the total.

Usage:
    uv run src/count_sor.py
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT_DIR = ROOT / "data" / "text"
PHRASE = re.compile(r"science[\s-]+of[\s-]+reading", re.I)


def main() -> None:
    files = sorted(TEXT_DIR.glob("SCH-*.txt"))
    assert len(files) == 50, f"expected 50 SCH texts, found {len(files)}"
    counts = {f.stem: len(PHRASE.findall(f.read_text(encoding="utf-8"))) for f in files}
    for doc_id, n in counts.items():
        print(f"{doc_id}\t{n}")
    print(f"Total\t{sum(counts.values())}")
    print(f"Documents with at least one\t{sum(1 for n in counts.values() if n)} of 50")


if __name__ == "__main__":
    main()
