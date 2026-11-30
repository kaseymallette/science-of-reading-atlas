"""Dot charts of semantic similarity: each corpus's mean similarity to each definition.

One small chart per definition (10 in all), each with one dot per corpus. A dot is the
mean, over the corpus's 50 documents, of each document's similarity to the definition.
Scores sit between about 0.5 and 0.7, so dots on a shared 0.50-0.75 axis are used
instead of bars from zero, which would hide the differences. Each corpus keeps the
same position, and dots are colored by domain. Charts follow the order of
subject_definitions.md, matching the matrix in document_report.md.

Reads data/similarity/document_similarity.csv (written by src/similarity.py).

Output:
    data/similarity/similarity_by_definition.png

Usage:
    uv run src/plot_similarity.py
"""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "similarity"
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
XMIN, XMAX = 0.50, 0.75


def main() -> None:
    rows = list(csv.DictReader((OUT / "document_similarity.csv").open(encoding="utf-8")))
    fixed = {"doc_id", "title", "corpus", "domain", "date", "state", "n_passages",
             "top_subject"}
    definitions = [k for k in rows[0] if k not in fixed]

    def mean(values: list[float]) -> float:
        return sum(values) / len(values)

    overall = {d: mean([float(r[d]) for r in rows]) for d in definitions}
    corpus_mean = {(d, c): mean([float(r[d]) for r in rows if r["corpus"] == c])
                   for d in definitions for c, _ in CORPORA}

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
    fig, axes = plt.subplots(5, 2, figsize=(12, 14.5), sharex=True)
    fig.patch.set_facecolor("white")
    names = [c for c, _ in CORPORA]
    y = list(range(len(names)))[::-1]  # first corpus at the top

    for ax, d in zip(axes.flat, definitions):
        vals = [corpus_mean[d, c] for c in names]
        for yi, v, (_, dom) in zip(y, vals, CORPORA):
            ax.plot([XMIN, v], [yi, yi], color=GRID, linewidth=1.5, zorder=1)
            ax.scatter(v, yi, s=70, color=DOMAIN_COLORS[dom], edgecolor="white",
                       linewidth=2, zorder=3)
            ax.text(v + 0.006, yi, f"{v:.3f}", va="center", ha="left", fontsize=8, color=INK)
        ax.set_title(f"{d} (all: {overall[d]:.3f})", loc="left", fontsize=10,
                     color=INK, fontweight="bold")
        ax.set_yticks(y, names, fontsize=8.5, color=INK)
        ax.set_ylim(-0.6, len(names) - 0.4)
        ax.set_xlim(XMIN, XMAX)
        ax.set_xticks([0.50, 0.55, 0.60, 0.65, 0.70, 0.75],
                      ["0.50", "0.55", "0.60", "0.65", "0.70", "0.75"], color=MUTED, fontsize=8)
        ax.grid(axis="x", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(length=0)

    fig.legend(handles=[Line2D([], [], marker="o", linestyle="", markersize=8,
                               color=c, label=dom) for dom, c in DOMAIN_COLORS.items()],
               loc="upper right", ncol=3, frameon=False, fontsize=9,
               bbox_to_anchor=(0.98, 0.985))
    fig.suptitle("Mean similarity to each definition, by corpus",
                 x=0.02, y=0.99, ha="left", fontsize=13, color=INK, fontweight="bold")
    fig.text(0.02, 0.968, "Axis starts at 0.50. Definitions in the order of subject_definitions.md.",
             ha="left", fontsize=9, color=MUTED)
    fig.tight_layout(rect=(0, 0, 1, 0.965), h_pad=2.2, w_pad=3)
    out = OUT / "similarity_by_definition.png"
    fig.savefig(out, dpi=160)
    print(f"-> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
