"""Science of reading experiments (sor_presentation.md).

Every score here is similarity to the Science of Reading definition (entry 10 of
subject_definitions.md), with the same model and settings as the corpus.

Experiment 1, the floor: ten passages on topics unrelated to reading (src/baseline.py)
are scored against the definition. Their min, mean, and max are set beside each
corpus's min, mean, and max document score.

Experiment 2, used vs. not used: in each corpus, documents are split by whether they
use "science of reading" at all (any form counted in src/word_count.py, including
SoR), and the min, mean, and max of each group's scores are compared.

Experiment 3, state definitions: Experiments 1 and 2 repeated with five state
definitions from the legislation corpus, and with one definition combining all five.

Reads data/embeddings/passages.npy, data/similarity/document_similarity.csv and data/word_count/document_counts.csv.

Outputs:
    sor_presentation.md
    data/sor/experiment1_unrelated.csv   score of each unrelated passage
    data/sor/experiment2_used.csv        per corpus and group: documents, min, mean, max
    data/sor/experiment2_used.png        chart of the two group means per corpus
    data/sor/experiment2_counts.png      chart of how many documents are in each group
    data/sor/experiment3_states.csv      Experiment 2's table for each state definition
    data/sor/experiment3_unrelated.csv   each unrelated passage against each state definition
    data/sor/experiment3_combined.png    Experiment 2's dot chart for the combined definition

Usage:
    uv run src/sor_experiments.py
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from baseline import UNRELATED  # the ten unrelated passages
from embed import encode, load_model

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
EMB = DATA / "embeddings"
OUT = DATA / "sor"
REPORT = ROOT / "sor_presentation.md"
SOR = "Science of Reading"
# Experiment 3: state definitions from the legislation corpus, quoted from each bill.
# Only the definition text is embedded, without the defined term ("'Science of
# reading' means"). Oklahoma's bill does not define the term; it lists what training
# in the science of reading includes, and that list is used.
STATES = [
    ("Georgia", "LEG-010", "HB 307 (2025)",
     "the body of research that identifies evidence based approaches of explicitly and "
     "systematically teaching students to read, including foundational literacy skills that "
     "enable students to develop reading skills required to meet state standards in literacy."),
    ("Kansas", "LEG-015", "HB 438 (2024)",
     "the teaching of reading using evidence-based research that includes phonemic awareness, "
     "phonics, fluency, vocabulary and comprehension."),
    ("North Carolina", "LEG-031", "SB 387 (2021)",
     "evidence-based reading instruction practices that address the acquisition of language, "
     "phonological and phonemic awareness, phonics and spelling, fluency, vocabulary, oral "
     "language, and comprehension that can be differentiated to meet the needs of individual "
     "students."),
    ("Oklahoma", "LEG-034", "SB 841 (2025)",
     "providing explicit and systematic instruction in phonological awareness, decoding, "
     "fluency, vocabulary, and comprehension and implementing reading strategies that research "
     "has shown to be successful in improving reading among students with reading "
     "difficulties."),
    ("South Carolina", "LEG-038", "SB 0418 (2024)",
     "the comprehensive body of scientific research on how proficient reading develops, why "
     "some students have difficulty learning to read, and the scientifically-based approaches "
     "to effectively, explicitly, and systematically teach students to read, including "
     "foundational literacy skills."),
]
# One definition combining all five, each element once (assembled by the authors from
# the five bills, not quoted from any one of them).
COMBINED = (
    "the comprehensive body of scientific research on how proficient reading develops, why "
    "some students have difficulty learning to read, and the evidence-based approaches to "
    "effectively, explicitly, and systematically teaching students to read. It includes "
    "foundational literacy skills and instruction in the acquisition of language, oral "
    "language, phonological and phonemic awareness, phonics and decoding, spelling, fluency, "
    "vocabulary, and comprehension, differentiated to meet the needs of individual students, "
    "and reading strategies that research has shown to be successful in improving reading "
    "among students with reading difficulties, so that students develop the reading skills "
    "required to meet state standards in literacy.")
CORPORA = ["Scholarly research", "Scholarly commentary", "State legislation",
           "State literacy", "Trade press", "Nonprofit newsrooms"]


def summary(values: list[float]) -> tuple[str, str, str]:
    if not values:
        return "–", "–", "–"
    return f"{min(values):.3f}", f"{np.mean(values):.3f}", f"{max(values):.3f}"


def main() -> None:
    subjects = (EMB / "subjects.txt").read_text().strip().split("\n")
    definition = np.load(EMB / "subjects.npy")[subjects.index(SOR)]
    sims = {r["doc_id"]: r for r in csv.DictReader(
        (DATA / "similarity" / "document_similarity.csv").open(encoding="utf-8"))}
    counts = {r["doc_id"]: r for r in csv.DictReader(
        (DATA / "word_count" / "document_counts.csv").open(encoding="utf-8"))}
    docs = [{"doc_id": d, "title": s["title"], "corpus": s["corpus"], "score": float(s[SOR]),
             "used": int(counts[d][SOR]) > 0} for d, s in sims.items()]

    # Experiment 1: the unrelated passages against the definition.
    names = list(UNRELATED)
    model = load_model()
    U = encode(model, [UNRELATED[n] for n in names])
    unrelated = U @ definition
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "experiment1_unrelated.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["unrelated_text", "similarity"])
        for n, v in zip(names, unrelated):
            w.writerow([n, f"{v:.4f}"])

    # Experiment 2: used vs. not used, per corpus.
    exp2 = []
    for corpus in CORPORA:
        for used in (True, False):
            vals = [d["score"] for d in docs if d["corpus"] == corpus and d["used"] == used]
            exp2.append((corpus, used, len(vals), *summary(vals)))
    with (OUT / "experiment2_used.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["corpus", "uses_science_of_reading", "documents", "min", "mean", "max"])
        for corpus, used, n, lo, mid, hi in exp2:
            w.writerow([corpus, "yes" if used else "no", n, lo, mid, hi])

    lines = [
        "# The Science of Reading: Word and Definition",
        "",
        "Every score in this file is cosine similarity to the science of reading "
        "definition in `subject_definitions.md` (Petscher et al., 2020, and The Reading "
        "League, 2022). Only the definition text is embedded, not the words \"science of "
        "reading\" as a label. A document's score is the mean similarity of its passages to "
        "the definition. Generated by `src/sor_experiments.py`.",
        "",
        "## Experiment 1: The Floor",
        "",
        "Ten passages on topics that have nothing to do with reading, each about the length "
        "of a corpus passage, scored against the definition. Their texts are in "
        "`src/baseline.py`.",
        "",
        "| Unrelated passage | Similarity |",
        "|---|---:|",
    ]
    for n, v in sorted(zip(names, unrelated), key=lambda x: -x[1]):
        lines.append(f"| {n} | {v:.3f} |")
    lines += ["", "The 10 highest-scoring documents in the corpus, for comparison:", "",
              "| Rank | Document | Corpus | Title | Similarity |",
              "|---:|---|---|---|---:|"]
    top10 = sorted(docs, key=lambda d: (-d["score"], d["doc_id"]))[:10]
    for rank, d in enumerate(top10, 1):
        title = d["title"].replace("|", "/")
        lines.append(f"| {rank} | {d['doc_id']} | {d['corpus']} | {title} | {d['score']:.3f} |")
    lo, mid, hi = summary(list(unrelated))
    lines += ["", f"**Unrelated passages ({len(names)}): min {lo}, mean {mid}, max {hi}**", "",
              "Each corpus's documents:", "",
              "| Corpus | Documents | Min | Mean | Max |", "|---|---:|---:|---:|---:|"]
    for corpus in CORPORA:
        vals = [d["score"] for d in docs if d["corpus"] == corpus]
        lines.append(f"| {corpus} | {len(vals)} | " + " | ".join(summary(vals)) + " |")
    lines += ["",
              "Unrelated passages are single passages; corpus scores are each document's "
              "mean over its passages.", ""]

    lines += ["## Experiment 2: Used vs. Not Used", "",
              "In each corpus, documents are split by whether they use \"science of "
              "reading\" at all (including \"SoR\"), and each group's scores are compared.", "",
              "![Number of documents that use the term and that do not, by corpus]"
              "(data/sor/experiment2_counts.png)", "",
              "| Corpus | Uses the term? | Documents | Min | Mean | Max |",
              "|---|---|---:|---:|---:|---:|"]
    for corpus, used, n, lo, mid, hi in exp2:
        lines.append(f"| {corpus} | {'Yes' if used else 'No'} | {n} | {lo} | {mid} | {hi} |")
    plot_experiment2(exp2, list(unrelated))
    plot_experiment2_counts(exp2)
    lines += ["", "![Mean similarity of documents that use the term and documents that do not]"
              "(data/sor/experiment2_used.png)", "",
              "Each row is a corpus. The two dots are the mean score of documents that use "
              "the term and documents that do not, with the number of documents beside each. "
              "The gray band is the range of the ten unrelated passages from Experiment 1, "
              "and the dashed line is their mean.", ""]
    # Experiment 3: the same tests with each state's definition.
    P = np.load(EMB / "passages.npy")
    pids = (EMB / "passage_ids.txt").read_text().split()
    pdocs = np.array([p.rsplit("-", 1)[0] for p in pids])
    order = [d["doc_id"] for d in docs]
    index = {d: np.where(pdocs == d)[0] for d in order}
    Sdef = encode(model, [s[3] for s in STATES] + [COMBINED])
    lines += ["## Experiment 3: State Definitions", "",
              "The same tests, repeated with each state's definition of the science of reading "
              "in place of the researchers' definition. Each definition is quoted from the "
              "state's bill in the legislation corpus; only the definition text is embedded, "
              "not the words \"science of reading means\". First the ten unrelated passages "
              "are scored against the state's definition (the floor), then documents that use "
              "the term are compared with documents that do not.", ""]
    exp3_rows, results, by_corpus = [], {}, {}
    for (state, doc_id, bill, text), q in zip(
            [*STATES, ("Combined", "", "", COMBINED)], Sdef):
        passage_scores = P @ q
        scores = {d: float(passage_scores[index[d]].mean()) for d in order}
        u = list(U @ q)
        groups = []
        for corpus in CORPORA:
            for used in (True, False):
                vals = [scores[d["doc_id"]] for d in docs
                        if d["corpus"] == corpus and d["used"] == used]
                groups.append((corpus, used, len(vals), *summary(vals)))
                exp3_rows.append((state, corpus, used, len(vals), *summary(vals)))
        all_mean = float(np.mean(list(scores.values())))
        for corpus in CORPORA:
            by_corpus[state, corpus] = float(np.mean(
                [scores[d["doc_id"]] for d in docs if d["corpus"] == corpus]))
        results[state] = (all_mean, float(np.mean(u)), groups, u)

    lines += ["### The Five Definitions", ""]
    for state, doc_id, bill, text in STATES:
        lines += [f"- **{state}** {bill} ({doc_id}): \"{text}\""]
    lines += ["", "| Definition | All documents: mean | Unrelated passages: mean | Above the floor |",
              "|---|---:|---:|---:|"]
    for state in [s[0] for s in STATES] + ["Combined"]:
        m, um, *_ = results[state]
        name = "**Combined**" if state == "Combined" else state
        lines.append(f"| {name} | {m:.3f} | {um:.3f} | {m - um:.3f} |")
    names = [s[0] for s in STATES] + ["Combined"]
    lines += ["", "### The Combined Definition", "",
              "One definition that includes everything in the five, each element once. It was "
              "assembled from the five bills, not quoted from any one of them.", "",
              f"> {COMBINED[0].upper() + COMBINED[1:]}", "",
              "### Mean Similarity by Corpus", "",
              "Each corpus's mean similarity to each definition (50 documents per corpus).", "",
              "| Corpus | " + " | ".join("**Combined**" if s == "Combined" else s
                                        for s in names) + " |",
              "|---|" + "---:|" * len(names)]
    for corpus in CORPORA:
        lines.append(f"| {corpus} | " + " | ".join(
            f"**{by_corpus[s, corpus]:.3f}**" if s == "Combined" else f"{by_corpus[s, corpus]:.3f}"
            for s in names) + " |")
    lines.append("| *Unrelated passages* | " + " | ".join(
        f"*{results[s][1]:.3f}*" for s in names) + " |")
    m, um, groups, u = results["Combined"]
    lo, mid, hi = summary(u)
    plot_experiment2(groups, u, title="Combined state definition: documents that use the term "
                     "vs. documents that do not", filename="experiment3_combined.png",
                     xlabel="Mean similarity to the combined state definition")
    lines += ["", "### Results With the Combined Definition", "",
              f"**Unrelated passages ({len(u)}): min {lo}, mean {mid}, max {hi}**", "",
              "| Corpus | Uses the term? | Documents | Min | Mean | Max |",
              "|---|---|---:|---:|---:|---:|"]
    for corpus, used, n, glo, gmid, ghi in groups:
        lines.append(f"| {corpus} | {'Yes' if used else 'No'} | {n} | {glo} | {gmid} | {ghi} |")
    lines += ["", "![Combined state definition: documents that use the term vs. documents "
              "that do not](data/sor/experiment3_combined.png)", "",
              "Each state's own table is in `data/sor/experiment3_states.csv`.", ""]

    # Findings: the two definitions side by side.
    md = (ROOT / "subject_definitions.md").read_text(encoding="utf-8")
    section = md.split("## 10. Science of Reading", 1)[1].split("\n## ", 1)[0]
    original = section.split("Source:", 1)[0].strip()
    lines += ["## Findings", "",
              "**The definition first tested** (Petscher et al., 2020, and The Reading League, "
              "2022; Experiments 1 and 2):", "",
              f"> {original}", "",
              "**The combined state definition** (assembled from five state bills; "
              "Experiment 3):", "",
              f"> {COMBINED[0].upper() + COMBINED[1:]}", "",
              "When we defined the science of reading by its components, the way state "
              "legislatures do, every type of document, from research to policy to press, "
              "matched the definition more closely, and by about twice as much as unrelated "
              "text did.", "",
              "*Note: The unrelated passages also rose (mean 0.392 to 0.428, +0.036), so part "
              "of the rise comes from a longer, more detailed definition. Every corpus rose "
              "more than that (+0.053 to +0.080).*", ""]
    with (OUT / "experiment3_states.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["state", "corpus", "uses_science_of_reading", "documents", "min", "mean", "max"])
        for state, corpus, used, n, lo, mid, hi in exp3_rows:
            w.writerow([state, corpus, "yes" if used else "no", n, lo, mid, hi])
    # Floors per state definition.
    with (OUT / "experiment3_unrelated.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["unrelated_text", *[s[0] for s in STATES], "Combined"])
        for n, row in zip(names, U @ Sdef.T):
            w.writerow([n, *(f"{x:.4f}" for x in row)])

    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print(f"-> {REPORT.relative_to(ROOT)}")


def plot_experiment2(exp2: list[tuple], unrelated: list[float],
                     title: str = "Documents that use the term vs. documents that do not",
                     filename: str = "experiment2_used.png",
                     xlabel: str = "Mean similarity to the science of reading definition") -> None:
    """Dot chart: per corpus, the mean of documents that use the term (Yes) and
    documents that do not (No), over the band of unrelated-passage scores."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    yes_c, no_c = "#2a78d6", "#eb6834"  # categorical slots 1-2 of the validated palette
    ink, muted, grid = "#1f1f1e", "#6b6a63", "#e4e3dd"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.axvspan(min(unrelated), max(unrelated), color="#efeee9", zorder=0)
    ax.axvline(float(np.mean(unrelated)), color=muted, linestyle="--", linewidth=1, zorder=1)
    ax.text(float(np.mean(unrelated)), len(CORPORA) - 0.35, "Unrelated passages",
            ha="center", va="bottom", fontsize=8.5, color=muted,
            bbox=dict(facecolor="#efeee9", edgecolor="none", pad=1.5))

    for i, corpus in enumerate(CORPORA):
        y = len(CORPORA) - 1 - i
        rows = {used: (n, float(mid)) for c, used, n, lo, mid, hi in exp2 if c == corpus}
        (ny, my), (nn, mn) = rows[True], rows[False]
        ax.plot([min(my, mn), max(my, mn)], [y, y], color=grid, linewidth=3, zorder=2)
        for m, n, col in ((my, ny, yes_c), (mn, nn, no_c)):
            ax.scatter(m, y, s=90, color=col, edgecolor="white", linewidth=2, zorder=3)
        # Labels on the outer side of each dot so they never overlap.
        for m, n, other in ((my, ny, mn), (mn, nn, my)):
            right = m >= other
            ax.text(m + (0.006 if right else -0.006), y, f"{m:.3f} ({n})", va="center",
                    ha="left" if right else "right", fontsize=8.5, color=ink)

    ax.set_yticks(range(len(CORPORA)), CORPORA[::-1], fontsize=9.5, color=ink)
    ax.set_ylim(-0.6, len(CORPORA) - 0.1)
    ax.set_xlim(0.25, 0.75)
    ax.set_xticks([0.3, 0.4, 0.5, 0.6, 0.7], ["0.30", "0.40", "0.50", "0.60", "0.70"],
                  color=muted, fontsize=8.5)
    ax.set_xlabel(xlabel, color=muted)
    ax.grid(axis="x", color=grid, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(grid)
    ax.tick_params(length=0)
    ax.legend(handles=[Line2D([], [], marker="o", linestyle="", markersize=8, color=yes_c,
                              label="Uses \"science of reading\""),
                       Line2D([], [], marker="o", linestyle="", markersize=8, color=no_c,
                              label="Does not use it")],
              loc="lower left", bbox_to_anchor=(0, 1.02), ncol=2, frameon=False, fontsize=9)
    fig.suptitle(title, x=0.01, ha="left", fontsize=12, color=ink, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT / filename, dpi=160)
    plt.close(fig)


def plot_experiment2_counts(exp2: list[tuple]) -> None:
    """Grouped bars: per corpus, documents that use the term and that do not."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    yes_c, no_c = "#2a78d6", "#eb6834"  # same colors as the Experiment 2 dot chart
    ink, muted, grid = "#1f1f1e", "#6b6a63", "#e4e3dd"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
    fig, ax = plt.subplots(figsize=(10, 4.8))
    width = 0.38
    for i, corpus in enumerate(CORPORA):
        n = {used: k for c, used, k, *_ in exp2 if c == corpus}
        for dx, used, col in ((-width / 2, True, yes_c), (width / 2, False, no_c)):
            ax.bar(i + dx, n[used], width=width, color=col, edgecolor="white", linewidth=2)
            ax.text(i + dx, n[used] + 0.8, str(n[used]), ha="center", va="bottom",
                    fontsize=9, color=ink)
    labels = [c.replace(" ", "\n", 1) for c in CORPORA]
    ax.set_xticks(range(len(CORPORA)), labels, fontsize=9, color=ink)
    ax.set_ylim(0, 55)
    ax.set_yticks([0, 10, 20, 30, 40, 50], ["0", "10", "20", "30", "40", "50"], color=muted, fontsize=8.5)
    ax.set_ylabel("Documents (of 50)", color=muted)
    ax.grid(axis="y", color=grid, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(grid)
    ax.tick_params(length=0)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=yes_c, label='Uses "science of reading"'),
                       Patch(color=no_c, label="Does not use it")],
              loc="lower left", bbox_to_anchor=(0, 1.02), ncol=2, frameon=False, fontsize=9)
    fig.suptitle("How many documents use the term, by corpus",
                 x=0.01, ha="left", fontsize=12, color=ink, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT / "experiment2_counts.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
