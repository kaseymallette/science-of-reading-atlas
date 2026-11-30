"""Bar charts of the word count: share of documents in each corpus that use each term.

One small chart per term (10 in all), each with one bar per corpus. Bar length is the
percentage of the corpus's 50 documents that use the term at least once; the label
gives the count ("39/50"). Every chart shares the same 0-100% axis, and each corpus
keeps the same position. Bars are colored by domain (scholarly, policy, popular
press). Charts are ordered by the overall ranking in word_count_report.md.

Reads data/word_count/corpus_counts.csv (written by src/word_count.py).

Output:
    data/word_count/documents_by_term.png

Usage:
    uv run src/plot_word_count.py
"""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "word_count"
CORPORA = [  # (name, domain), in README order
    ("Scholarly research", "Scholarly"),
    ("Scholarly commentary", "Scholarly"),
    ("State legislation", "Policy"),
    ("State literacy", "Policy"),
    ("Trade press", "Popular press"),
    ("Nonprofit newsrooms", "Popular press"),
]
# Categorical slots 1-3 of the validated default palette (pass all-pairs CVD checks).
DOMAIN_COLORS = {"Scholarly": "#2a78d6", "Policy": "#eb6834", "Popular press": "#1baf7a"}
INK, MUTED, GRID = "#1f1f1e", "#6b6a63", "#e4e3dd"


def main() -> None:
    rows = list(csv.DictReader((OUT / "corpus_counts.csv").open(encoding="utf-8")))
    data = {(r["term"], r["corpus"]): r for r in rows}
    terms = list(dict.fromkeys(r["term"] for r in rows))
    # Same order as the report: share of all documents, then total uses.
    terms.sort(key=lambda t: (-int(data[t, "All corpora"]["documents_using"]),
                              -int(data[t, "All corpora"]["uses"]), t))

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
    fig, axes = plt.subplots(5, 2, figsize=(12, 14.5), sharex=True)
    fig.patch.set_facecolor("white")
    names = [c for c, _ in CORPORA]
    y = list(range(len(names)))[::-1]  # first corpus at the top

    for ax, term in zip(axes.flat, terms):
        pct = [float(data[term, c]["percent_documents_using"]) for c in names]
        n = [int(data[term, c]["documents_using"]) for c in names]
        colors = [DOMAIN_COLORS[d] for _, d in CORPORA]
        ax.barh(y, pct, height=0.7, color=colors, edgecolor="white", linewidth=2)
        for yi, p, k in zip(y, pct, n):
            ax.text(p + 1.5, yi, f"{k}/50", va="center", ha="left", fontsize=8, color=INK)
        overall = data[term, "All corpora"]
        ax.set_title(f"{term} ({overall['documents_using']}/300, "
                     f"{float(overall['percent_documents_using']):.0f}%)",
                     loc="left", fontsize=10, color=INK, fontweight="bold")
        ax.set_yticks(y, names, fontsize=8.5, color=INK)
        ax.set_xlim(0, 112)
        ax.set_xticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"],
                      color=MUTED, fontsize=8)
        ax.grid(axis="x", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(length=0)

    fig.legend(handles=[Patch(color=c, label=d) for d, c in DOMAIN_COLORS.items()],
               loc="upper right", ncol=3, frameon=False, fontsize=9,
               bbox_to_anchor=(0.98, 0.985))
    fig.suptitle("Share of documents that use each term, by corpus",
                 x=0.02, y=0.99, ha="left", fontsize=13, color=INK, fontweight="bold")
    fig.text(0.02, 0.968, "Each corpus has 50 documents. Terms ordered by share of all "
             "300 documents.", ha="left", fontsize=9, color=MUTED)
    fig.tight_layout(rect=(0, 0, 1, 0.965), h_pad=2.2, w_pad=3)
    out = OUT / "documents_by_term.png"
    fig.savefig(out, dpi=160)
    print(f"-> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
