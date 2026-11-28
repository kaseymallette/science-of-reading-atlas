# Science of Reading Atlas

A computational comparative analysis of the semantic representation of the science of reading across scholarly research, popular press, state legislation, and state educational agencies.

## Research Question

How does the semantic representation of the major subject areas of the science of reading vary across different sources of information?

## Setup

### Requirements

- Python 3.14
- [uv](https://docs.astral.sh/uv/)

On Apple Silicon Macs, use a native arm64 build of uv. An Intel (x86_64) build runs under Rosetta and installs packages for the wrong architecture. To check:

```bash
file "$(which uv)"
```

To install uv:

```bash
python3 -m pip install uv
```

### Installation

```bash
git clone https://github.com/kaseymallette/science-of-reading-atlas.git
cd science-of-reading-atlas
uv sync
```

`uv sync` creates `.venv` and installs the exact dependency versions pinned in `uv.lock`.

### Environment Variables

Copy the sample environment file and add your keys:

```bash
cp .env.example .env
```

The pipeline loads `.env` automatically. `.env` is gitignored, so keys are never committed. Variables set in the shell take precedence over `.env`.

| Variable | Required | Purpose |
|---|---|---|
| `OPENAI_API_KEY` | Yes, for screening | OpenAI language-model screening (Section 1.6) |
| `OPENAI_MODEL` | No | Screening model; defaults to `gpt-6.1-sol` |
| `OPENAI_REASONING_EFFORT` | No | Screening reasoning effort; defaults to `medium` |
| `OPENALEX_API_KEY` | No | Free key from [OpenAlex](https://openalex.org/settings/api) for a higher daily request limit |

### Usage

Scholarly research corpus:

```bash
uv run src/collect_openalex.py inventory
uv run src/collect_openalex.py select
```

`inventory` runs the 10 OpenAlex searches and saves them to `data/inventory/scholarly/`. `select` screens candidates in seed-42 order and writes `data/manifest.csv`, `data/screening_log.csv`, and full-text PDFs to `data/raw/scholarly/`. Raw files are not committed to the repository.

## 1. Data Collection

### 1.1 Corpora

The study consists of four distinct document corpora, with 50 documents per corpus.

| Corpus | Data Source | Documents |
|---|---|---:|
| Scholarly research | OpenAlex | 50 |
| Popular press | Education Week | 50 |
| State legislation | Shanker Institute and LegiScan | 50 |
| State educational agencies | The Reading League Compass | 50 |
| **Total** | | **200** |

The legislative and educational agency corpora will cover all 50 U.S. states, with one document per state per corpus. Washington, D.C., and U.S. territories are excluded.

### 1.2 Temporal Scope

Documents published or enacted from January 1, 2000, onward.

### 1.3 Inclusion Criteria

All documents must:

- Be written in English.
- Concern K–3 reading development or instruction in the United States.
- Fall within the specified temporal scope.
- Have accessible full text.

Corpus-specific inclusion and exclusion criteria:

| Corpus | Include | Exclude |
|---|---|---|
| Scholarly research | Peer-reviewed empirical journal articles | Editorials, dissertations, literature reviews |
| Popular press | Reported articles concerning reading instruction | Opinion pieces, advertisements |
| State legislation | Enacted bills containing reading-related provisions | Failed or pending bills |
| State educational agencies | Official instructional standards, regulations, and literacy guidance | Unofficial third-party summaries |

### 1.4 Search Strategy

Popular press, state legislation, and state educational agency documents will be identified through broad searches concerning reading development and instruction, rather than searches for individual subject areas.

Scholarly research articles will be identified through 10 search groups: one for each of the nine subject areas in Section 2.2, plus one for English learners. The English learners search group is used for document selection only and is not added to the subject taxonomy. It replaces an earlier general science of reading search group, which returned too few eligible articles because the term is recent and rarely used in peer-reviewed research.

All searches are run once, and the search date is recorded.

**Scholarly research (OpenAlex).** Each search group matches its term against titles and abstracts, combined with `kindergarten OR "first grade" OR "second grade" OR "third grade" OR "early elementary"`. Results are filtered to English-language, open-access journal articles published on or after January 1, 2000, with at least one author affiliated with a U.S. institution.

| Search Group | Search Term |
|---|---|
| Phonemic awareness | `"phonemic awareness"` |
| Phonics | `"phonics"` |
| Fluency | `"reading fluency"` |
| Vocabulary | `"vocabulary instruction"` |
| Reading comprehension | `"reading comprehension"` |
| Oral language | `"oral language"` |
| Background knowledge | `"background knowledge" OR "prior knowledge"` |
| Motivation and engagement | `"reading motivation" OR "reading engagement"` |
| Writing | `"writing instruction"` |
| English learners | `"English learners" OR "English language learners" OR "dual language learners" OR bilingual` |

**Popular press (Education Week).** The inventory is the combined results of the searches `"reading instruction"`, `"early literacy"`, and `"science of reading"`. Articles are retrieved without authentication. Articles whose full text cannot be retrieved are excluded under the accessible full text criterion, so the corpus is limited to freely accessible articles.

**State legislation (Shanker Institute and LegiScan).** Each state's inventory consists of the enacted laws listed for that state by the Shanker Institute, plus LegiScan bills with Passed status whose subject or title includes "reading" or "literacy". The final enacted text from LegiScan is used: the chaptered text where available, otherwise the enrolled text.

**State educational agencies (The Reading League Compass).** Each state's inventory consists of all documents listed for that state in The Reading League Compass.

### 1.5 Document Selection

States are not randomly selected. Randomization applies only to document selection.

Before sorting, source URLs are normalized: scholarly articles use their DOI URL (`https://doi.org/...`); all other URLs use `https`, a lowercase host, no trailing slash, no fragment, and no tracking parameters. Duplicate URLs are removed.

Each search group (scholarly research), the popular press inventory, and each state's inventory (state legislation and state educational agencies) is sorted by normalized source URL and shuffled with its own `random.Random(42)` generator in Python. Candidates are screened against the inclusion criteria in shuffled order, without replacement, until the quota is filled:

- Scholarly research: 5 eligible articles from each search group, for a total of 50. Search groups are processed in the order listed in Section 1.4. An article already screened in an earlier search group is not screened again; its earlier decision applies.
- Popular press: 50 eligible articles.
- State legislation: one eligible enacted legislative document per state.
- State educational agencies: one eligible official educational agency document per state.

Any state for which an eligible document cannot be obtained will be recorded. Documents from another state will not be substituted.

### 1.6 Screening

Criteria that can be verified from source metadata (document type, language, date, open-access status, enactment status, and state) are checked automatically.

For scholarly research, accessible full text means a PDF that yields at least 5,000 characters of extractable text and can be retrieved from, in order: a PDF link listed in OpenAlex; a PDF link declared (`citation_pdf_url`) on an open-access landing page or DOI page listed in OpenAlex; or ERIC, for a record with an exactly matching title. Articles available only as HTML are excluded.

The remaining criteria (K–3 relevance, empirical versus review articles, and reported versus opinion articles) are screened by an OpenAI language model (`gpt-6.1-sol`, medium reasoning effort) against the inclusion criteria in Section 1.3. A document concerns K–3 reading if its primary focus is children in kindergarten through grade 3 or beginning readers. For empirical studies, participants and reading outcomes must be in prekindergarten through grade 3; studies that use early measures only to predict reading in grade 4 or later are excluded. Borderline documents are excluded.

Every screening decision and its reason are recorded in a screening log. A random sample of 20 decisions is reviewed by the researcher.

### 1.7 Metadata

Each document will retain the following metadata:

- Document ID
- Title
- Corpus
- Publication or enactment date
- Source URL
- State, where applicable
- SHA-256 hash of the original downloaded file, calculated before preprocessing

Downloaded source files are not redistributed in this repository. The SHA-256 hash identifies the exact file analyzed.

## 2. Subject Areas

### 2.1 Theoretical Framework

The study uses a predefined taxonomy informed by two foundational research syntheses:

- National Reading Panel (2000). [Teaching Children to Read](https://www.nichd.nih.gov/publications/pubs/nrp/Pages/report.aspx).
- Duke and Cartwright (2021). [The Science of Reading Progresses: Communicating Advances Beyond the Simple View of Reading](https://doi.org/10.1002/rrq.411).

### 2.2 Subject Taxonomy

The taxonomy consists of nine subject areas.

| Subject Area | Category |
|---|---|
| Phonemic awareness | National Reading Panel |
| Phonics | National Reading Panel |
| Fluency | National Reading Panel |
| Vocabulary | National Reading Panel |
| Reading comprehension | National Reading Panel |
| Oral language | Extended taxonomy |
| Background knowledge | Extended taxonomy |
| Motivation and engagement | Extended taxonomy |
| Writing | Extended taxonomy |

### 2.3 Subject Representation

Each subject area is represented by:

- One subject name.
- One domain-expert-authored definition.
- Supporting scholarly references.

The subject definitions are established before semantic analysis.

## 3. Text Processing

### 3.1 Text Extraction

Analyze the full substantive text of each document.

| Document Format | Extraction Method |
|---|---|
| PDF | PyMuPDF |
| HTML | Trafilatura |
| XML | Python-based XML extraction |

Remove non-content elements, including repeated headers and footers, website navigation, advertisements, page numbers, and bibliographies.

Retain substantive headings, body text, in-text citations, legislative definitions, requirements, and conditions.

Do not perform stemming, stop-word removal, or paraphrasing.

### 3.2 Passage Segmentation

Divide each document into sequential, non-overlapping passages using sentence-aware token windows.

- Maximum passage length: 250 content tokens.
- Tokenizer: embedding model tokenizer.
- Overlap: 0 tokens.
- Preserve complete sentences where possible.
- Split sentences exceeding the maximum token length.

Each passage retains its document ID, passage ID, sequence number, source-text offsets, token count, and extracted text.

## 4. Embeddings

### 4.1 Embedding Model

All embeddings are generated locally using Sentence Transformers.

| Parameter | Specification |
|---|---|
| Model | `BAAI/bge-small-en-v1.5` |
| Embedding dimensions | 384 |
| Maximum model input | 512 tokens |
| Normalization | L2 |
| Retrieval prompts | None |

Model reference: [BAAI/bge-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5).

### 4.2 Subject Embeddings

Concatenate each subject name and its corresponding definition into a single input string.

Format: `Subject name: Subject definition`

Generate one embedding per subject area, producing nine subject embeddings.

### 4.3 Passage Embeddings

Generate one embedding per document passage using the same model and encoding procedure.

L2-normalize all subject and passage embeddings.

## 5. Semantic Similarity

### 5.1 Cosine Similarity

Calculate cosine similarity between every passage embedding and every subject embedding.

Because all embeddings are L2-normalized, cosine similarity is calculated through matrix multiplication:

`S = P @ Q.T`

Where:

- `N` = total number of passages.
- `P` = passage embedding matrix of dimensions N × 384.
- `Q` = subject embedding matrix of dimensions 9 × 384.
- `S` = cosine similarity matrix of dimensions N × 9.

### 5.2 Measurement

Retain continuous cosine similarity scores without applying classification thresholds.

Each passage receives nine independent similarity scores. Subject areas are not mutually exclusive, and scores are not normalized to sum to one.

Cosine similarity measures semantic relatedness to the expert-defined subject areas. It does not establish subject presence, factual agreement, or causal transmission.

### 5.3 Output

The pipeline produces a passage-level similarity matrix containing one row per passage and one similarity score per subject area, with passage identifiers linking each observation to its original document.