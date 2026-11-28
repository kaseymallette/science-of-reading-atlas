# Science of Reading Atlas

A computational comparative analysis of the semantic representation of the science of reading across scholarly research, popular press, state legislation, and state educational agencies.

## Research Question

How does the semantic representation of the major subject areas of the science of reading vary across different sources of information?

## 1. Subject Areas

### 1.1 Theoretical Framework

The study uses a predefined taxonomy informed by two foundational research syntheses:

- National Reading Panel (2000). [Teaching Children to Read](https://www.nichd.nih.gov/publications/pubs/nrp/Pages/report.aspx).
- Duke and Cartwright (2021). [The Science of Reading Progresses: Communicating Advances Beyond the Simple View of Reading](https://doi.org/10.1002/rrq.411).

### 1.2 Subject Taxonomy

The taxonomy consists of 10 subject areas.

| Subject Area | Category |
|---|---|
| Phonemic awareness | National Reading Panel |
| Phonics | National Reading Panel |
| Fluency | National Reading Panel |
| Vocabulary | National Reading Panel |
| Reading comprehension | National Reading Panel |
| Oral language | Extended taxonomy |
| Assessment | Extended taxonomy |
| Motivation and engagement | Extended taxonomy |
| Writing and spelling | Extended taxonomy |
| Bilingual and English language learners | Extended taxonomy |

### 1.3 Subject Representation

Each subject area is represented by:

- One subject name.
- One domain-expert-authored definition.
- Supporting scholarly references.

The subject definitions are established before semantic analysis.

## 2. Data Collection

### 2.1 Corpora

The study consists of four distinct document corpora, with 50 documents per corpus.

| Corpus | Data Source | Documents |
|---|---|---:|
| Scholarly research | OpenAlex | 50 |
| Popular press | Education Week | 50 |
| State legislation | Shanker Institute | 50 |
| State educational agencies | The Reading League Compass | 50 |
| **Total** | | **200** |

The legislative and educational agency corpora will cover all 50 U.S. states, with one document per state per corpus. Washington, D.C., and U.S. territories are excluded.

### 2.2 Temporal Scope

Documents published or enacted from January 1, 2000, onward. Scholarly research and popular press are limited to 2016 through 2025.

### 2.3 Inclusion Criteria

All documents must:

- Be written in English.
- Concern K–3 reading development or instruction in the United States.
- Fall within the specified temporal scope.
- Have accessible full text.

Corpus-specific inclusion and exclusion criteria:

| Corpus | Include | Exclude |
|---|---|---|
| Scholarly research | Peer-reviewed journal articles, either empirical studies or practitioner articles that describe specific reading instruction methods and cite the research evidence for them, mainly about reading instruction or reading development (including the component skills in the ten subject areas) in school or classroom settings, including studies of teacher preparation, knowledge, or professional development for teaching K–3 reading | Editorials, opinion pieces, personal or reflective classroom accounts, tip lists and quick-ideas pieces, brief reports under 8 pages, studies mainly evaluating an app, software, game, or commercial product, dissertations, literature reviews, meta-analyses; conceptual papers that do not describe instructional approaches; neuroscience, brain-imaging, and genetics studies; studies mainly about developmental psychology, cognition, or general child development in which reading is one outcome among others |
| Popular press | Reported articles mainly about reading development or instruction in the early or elementary grades, including the preparation or professional development of the teachers who teach them (specific grades need not be named) | Opinion pieces, advertisements; articles mainly about middle or high school, adult literacy, or education politics; articles mainly about a product, app, media program, company, or fundraising campaign |
| State legislation | Enacted bills whose primary purpose is reading or literacy (including dyslexia bills), or that contain a named or substantive reading act or part (such as a "Reads Act"), even within a larger bill; reading provisions must apply to K–3 | Failed or pending bills; budget and appropriations bills that only fund programs; bills whose reading provisions are incidental |
| State educational agencies | Official instructional standards, regulations, and literacy guidance | Unofficial third-party summaries |

### 2.4 Search Strategy

Scholarly research and popular press are searched the same way, in three tiers: (1) science of reading: `"science of reading"`; (2) reading: `"reading"`, `"early literacy"`, or teacher education (`"teacher preparation"`, `"teacher education"`, `"teacher knowledge"`, `"professional development"`); (3) the ten subject areas in Section 1.2. Each document belongs to the first tier it matches. State legislation and state educational agency documents are identified through each state's listings.

All searches are run once, and the search date is recorded.

**Scholarly research (OpenAlex).** Searches match titles and abstracts for each publication year from 2016 through 2025. The first tier is `"science of reading"`, with no grade terms, because these articles rarely name grades; K–3 relevance is enforced at screening. The second and third tiers are combined with `kindergarten OR "first grade" OR "second grade" OR "third grade" OR "early elementary" OR "K-3" OR "primary grades" OR "early grades" OR "early literacy" OR "beginning readers" OR "young children" OR "struggling readers" OR "reading intervention" OR "reading interventions"`. The second tier is `"reading"`, `"early literacy"`, or a teacher education term (`"teacher preparation"`, `"teacher education"`, `"teacher knowledge"`, `"professional development"`) together with `"reading"` or `"literacy"`. The third tier is the same subject-area terms used for popular press: `"phonemic awareness"`, `"phonics"`, `"fluency"`, `"reading fluency"`, `"vocabulary"`, `"vocabulary instruction"`, `"comprehension"`, `"reading comprehension"`, `"oral language"`, `"motivation"`, `"reading motivation"`, `"engagement"`, `"reading engagement"`, `"English learners"`, `"English language learners"`, `"dual language learners"`, `"bilingual"`, `"assessment"`, `"reading assessment"`, `"screening"`, `"reading screening"`, `"progress monitoring"`, `"writing"`, `"writing instruction"`, `"spelling instruction"`, or `"spelling"`. Results are filtered to English-language, open-access journal articles with at least one author affiliated with a U.S. institution. Peer review is established from the journal: it must be listed in the Directory of Open Access Journals (DOAJ) or be an OpenAlex core source (journals meeting the CWTS Leiden criteria for peer-reviewed scholarly journals).

**Popular press (Education Week).** The inventory consists of Education Week articles from 2016 through 2025 listed in its public sitemap. Headlines are matched, as whole words, against three tiers, and each headline belongs to the first tier it matches: (1) science of reading: `"science of reading"`; (2) reading: `"reading"`, `"early literacy"`, `"teacher preparation"`, `"teacher prep"`, `"teacher education"`, `"teacher knowledge"`, or `"professional development"`; (3) the ten subject areas: `"phonemic awareness"`, `"phonics"`, `"fluency"`, `"reading fluency"`, `"vocabulary"`, `"vocabulary instruction"`, `"comprehension"`, `"reading comprehension"`, `"oral language"`, `"motivation"`, `"reading motivation"`, `"engagement"`, `"reading engagement"`, `"English learners"`, `"English language learners"`, `"dual language learners"`, `"bilingual"`, `"assessment"`, `"reading assessment"`, `"screening"`, `"reading screening"`, `"progress monitoring"`, `"writing"`, `"writing instruction"`, `"spelling instruction"`, or `"spelling"`. Subject phrases that contain "reading" also match the first tier, which takes precedence. Education Week's `robots.txt` disallows automated use of its site search, so the sitemap is used instead, and requests are spaced 10 seconds apart per its crawl delay. Opinion pieces, videos, and sponsored content are identified from the article URL. Articles are retrieved without authentication. Articles whose full text cannot be retrieved are excluded under the accessible full text criterion, so the corpus is limited to freely accessible articles.

**State legislation (Shanker Institute).** Each state's inventory consists of the enacted laws listed for that state in the Albert Shanker Institute's Survey of State Reading Legislation, retrieved from its "State View" sheet on Tableau Public with requests spaced 10 seconds apart per Tableau Public's crawl delay. The bill text used is the PDF linked for each law in the Shanker database.

**State educational agencies (The Reading League Compass).** Each state's inventory consists of all documents listed for that state in The Reading League Compass.

### 2.5 Document Selection

States are not randomly selected. Randomization applies only to scholarly research and popular press document selection.

Before sorting, source URLs are normalized: scholarly articles use their DOI URL (`https://doi.org/...`); all other URLs use `https`, a lowercase host, no trailing slash, no fragment, and no tracking parameters. Duplicate URLs are removed.

Each year and tier (scholarly research and popular press) is sorted by normalized source URL and shuffled with its own `random.Random(42)` generator in Python. Each state's inventory (state legislation and state educational agencies) is sorted from most recent to oldest by enactment or publication date. Documents with the same year are ordered by sorting on normalized source URL and shuffling with `random.Random(42)`. Candidates are screened against the inclusion criteria in that order, without replacement, until the quota is filled:

- Scholarly research: 5 eligible articles from each year from 2016 through 2025, for a total of 50. Within each year, candidates are screened in seeded order tier by tier: all science of reading candidates, then all reading candidates, then subject-area candidates.
- Popular press: 5 eligible articles from each year from 2016 through 2025, for a total of 50. Within each year, candidates are screened in seeded order tier by tier: all science of reading candidates, then all reading candidates, then subject-area candidates.
- State legislation: the most recent eligible enacted legislative document per state.
- State educational agencies: the most recent eligible official educational agency document per state.

Scholarly research candidates per year and tier:

| Year | Science of reading | Reading | Subject areas | Articles |
|---|---|---|---|---|
| 2016 | 1 | 122 | 175 | 5 |
| 2017 | 1 | 109 | 196 | 5 |
| 2018 | 1 | 127 | 194 | 5 |
| 2019 | 0 | 123 | 239 | 5 |
| 2020 | 4 | 107 | 221 | 5 |
| 2021 | 8 | 137 | 280 | 5 |
| 2022 | 4 | 128 | 307 | 5 |
| 2023 | 7 | 138 | 314 | 5 |
| 2024 | 12 | 142 | 281 | 5 |
| 2025 | 29 | 158 | 298 | 5 |

Popular press candidates per year and tier (opinion pieces, videos, and sponsored content removed):

| Year | Science of reading | Reading | Subject areas | Articles |
|---|---|---|---|---|
| 2016 | 0 | 72 | 68 | 5 |
| 2017 | 0 | 73 | 49 | 5 |
| 2018 | 0 | 28 | 47 | 5 |
| 2019 | 3 | 32 | 40 | 5 |
| 2020 | 6 | 25 | 26 | 5 |
| 2021 | 3 | 14 | 5 | 5 |
| 2022 | 8 | 25 | 14 | 5 |
| 2023 | 14 | 46 | 52 | 5 |
| 2024 | 16 | 33 | 36 | 5 |
| 2025 | 8 | 44 | 28 | 5 |

State legislation selected for each state (47 of 50 states; no eligible law for Hawaii, Massachusetts, or Washington):

| State | Laws in inventory | Selected law | Enacted | Document |
|---|---|---|---|---|
| Alabama | 13 | HB 430 | 2023 | LEG-001 |
| Alaska | 1 | HB 114 | 2022 | LEG-002 |
| Arizona | 13 | SB 1502 | 2025 | LEG-003 |
| Arkansas | 17 | SB 206 | 2025 | LEG-004 |
| California | 19 | SB 101 | 2025 | LEG-005 |
| Colorado | 16 | SB 25-200 | 2025 | LEG-006 |
| Connecticut | 14 | SB 14 | 2024 | LEG-007 |
| Delaware | 9 | HB 304 | 2022 | LEG-008 |
| Florida | 30 | CS/CS/HB 1255 | 2025 | LEG-009 |
| Georgia | 9 | HB 307 | 2025 | LEG-010 |
| Hawaii | 0 | None eligible: no enacted laws in the Shanker database | — | — |
| Idaho | 10 | S 1069 | 2025 | LEG-011 |
| Illinois | 11 | SB 1672 | 2025 | LEG-012 |
| Indiana | 19 | SB 0358 | 2025 | LEG-013 |
| Iowa | 9 | HF 2545 | 2024 | LEG-014 |
| Kansas | 7 | HB 438 | 2024 | LEG-015 |
| Kentucky | 15 | HB 240 | 2025 | LEG-016 |
| Louisiana | 22 | SB 336 | 2024 | LEG-017 |
| Maine | 2 | HP 981 | 2023 | LEG-018 |
| Maryland | 7 | HB 0475 | 2024 | LEG-019 |
| Massachusetts | 2 | None eligible: both laws are appropriations bills | — | — |
| Michigan | 15 | SB 0567 | 2024 | LEG-020 |
| Minnesota | 8 | HF 5 | 2025 | LEG-021 |
| Mississippi | 10 | SB 2681 | 2024 | LEG-022 |
| Missouri | 9 | MO SB 68 | 2025 | LEG-023 |
| Montana | 3 | HB 338 | 2025 | LEG-024 |
| Nebraska | 5 | LB 1284 | 2024 | LEG-025 |
| Nevada | 12 | SB 460 | 2025 | LEG-026 |
| New Hampshire | 2 | HB 1015 | 2024 | LEG-027 |
| New Jersey | 1 | A 2288 | 2024 | LEG-028 |
| New Mexico | 8 | HB 156 | 2025 | LEG-029 |
| New York | 4 | A.2687 | 2025 | LEG-030 |
| North Carolina | 6 | SB 387 | 2021 | LEG-031 |
| North Dakota | 4 | HB 1231 | 2023 | LEG-032 |
| Ohio | 10 | HB 101 | 2024 | LEG-033 |
| Oklahoma | 13 | SB 841 | 2025 | LEG-034 |
| Oregon | 4 | SB 141 | 2025 | LEG-035 |
| Pennsylvania | 4 | SB 801 | 2024 | LEG-036 |
| Rhode Island | 3 | HB 7164 | 2022 | LEG-037 |
| South Carolina | 3 | SB 0418 | 2024 | LEG-038 |
| South Dakota | 1 | HB 1175 | 2020 | LEG-039 |
| Tennessee | 5 | SB 2163 | 2022 | LEG-040 |
| Texas | 12 | HB 3928 | 2023 | LEG-041 |
| Utah | 21 | HB 76 | 2025 | LEG-042 |
| Vermont | 3 | HB 480 | 2025 | LEG-043 |
| Virginia | 35 | SB 955 | 2025 | LEG-044 |
| Washington | 6 | None eligible: five operating budgets and one bill not focused on reading | — | — |
| West Virginia | 3 | HB 5158 | 2024 | LEG-045 |
| Wisconsin | 5 | SB 45 | 2025 | LEG-046 |
| Wyoming | 3 | SF 0013 | 2025 | LEG-047 |

Any state for which an eligible document cannot be obtained will be recorded. Documents from another state will not be substituted.

### 2.6 Screening

Criteria that can be verified from source metadata (document type, language, date, open-access status, enactment status, and state) are checked automatically.

For scholarly research, accessible full text means a PDF of at least 8 pages that yields at least 5,000 characters of extractable text and can be retrieved from, in order: a PDF link listed in OpenAlex; a PDF link declared (`citation_pdf_url`) on an open-access landing page or DOI page listed in OpenAlex; or ERIC, for a record with an exactly matching title. Articles available only as HTML are excluded.

For popular press, accessible full text means the article page yields at least 2,000 characters of extracted text without authentication.

For state legislation, accessible full text means the bill text PDF linked in the Shanker database yields at least 1,000 characters of extractable text. Bills longer than 40,000 characters are screened on an excerpt: the first 4,000 characters plus every passage mentioning reading or literacy, each with six lines of context, capped at 40,000 characters.

The remaining criteria (K–3 relevance, empirical or research-based instructional articles versus reviews, and reported versus opinion articles) are screened by an OpenAI language model (`gpt-6.1-sol`, medium reasoning effort) against the inclusion criteria in Section 2.3. A document concerns K–3 reading if its primary focus is children in kindergarten through grade 3 or beginning readers. For empirical studies, participants and reading outcomes must be in prekindergarten through grade 3; studies that use early measures only to predict reading in grade 4 or later are excluded. Borderline documents are excluded.

Every screening decision and its reason are recorded in a screening log. A random sample of 20 decisions is reviewed by the researcher.

### 2.7 Metadata

Each document will retain the following metadata:

- Document ID
- Title
- Corpus
- Publication or enactment date
- Source URL
- State, where applicable
- SHA-256 hash of the original downloaded file, calculated before preprocessing

Downloaded source files are not redistributed in this repository. The SHA-256 hash identifies the exact file analyzed.

### 2.8 Conceptual Supplement

A supplemental scholarly corpus of 50 conceptual articles (document IDs `SCC-001` onward) is collected separately from the main scholarly corpus, so that analyses can be run with and without it.

- **Inclusion:** conceptual, theoretical, review, or commentary articles (including narrative research reviews, position papers, and critiques) whose main subject is the science of reading: its research base, its definition, the debates about it, or its implications for teaching beginning readers (prekindergarten through grade 3), including reading policy and teacher preparation. Authors may be from any country, because commentary is written from the author's own perspective; the main scholarly corpus remains limited to U.S. studies.
- **Exclusion:** empirical studies (these belong to the main scholarly corpus), statistical meta-analyses, short editorials, issue introductions, columns, interviews, book reviews, conference abstracts, corrections, dissertations, articles mainly about adolescent or adult reading, and articles under 8 pages.
- **Search:** OpenAlex journal articles in English, 2016–2025, with `"science of reading"` in the title or abstract, in peer-reviewed sources (DOAJ or OpenAlex core), with no open-access or country filter (195 candidates). There is no per-year quota.
- **Researcher-selected articles:** seven articles were chosen by the researchers before seeded selection (`SCC-001` to `SCC-007`): five from the *Reading Research Quarterly* science of reading special issue (2020–2021), Reinking et al. (2023), and Castles, Rastle, and Nation (2018). The last does not match the search phrase and was added by the researchers.
- **Seeded selection:** the remaining candidates are sorted by normalized source URL, shuffled with `random.Random(42)`, and screened in that order until the corpus reaches 50. Open-access articles are screened on full text. Paywalled articles are screened on their abstract; those that pass are retrieved manually by the researchers (`data/manual_retrieval_conceptual.csv`) and screened again on full text.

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

Generate one embedding per subject area, producing 10 subject embeddings.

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
- `Q` = subject embedding matrix of dimensions 10 × 384.
- `S` = cosine similarity matrix of dimensions N × 10.

### 5.2 Measurement

Retain continuous cosine similarity scores without applying classification thresholds.

Each passage receives 10 independent similarity scores. Subject areas are not mutually exclusive, and scores are not normalized to sum to one.

Cosine similarity measures semantic relatedness to the expert-defined subject areas. It does not establish subject presence, factual agreement, or causal transmission.

### 5.3 Output

The pipeline produces a passage-level similarity matrix containing one row per passage and one similarity score per subject area, with passage identifiers linking each observation to its original document.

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

Copy the sample environment file and add your OpenAI API key:

```bash
cp .env.example .env
```

`.env.example` lists the available settings. `.env` is gitignored, so keys are never committed.

### Usage

Scholarly research corpus:

```bash
uv run src/collect_openalex.py inventory
uv run src/collect_openalex.py select
```

`inventory` runs the OpenAlex searches for each year and tier and saves `data/inventory/scholarly/openalex.json`. `select` screens 5 articles per year, tier by tier in seed-42 order, and writes `data/manifest.csv`, `data/screening_log.csv`, and full-text PDFs to `data/raw/scholarly/`. `select 2016 reading` screens one year and one tier only. Raw files are not committed to the repository.

Popular press corpus:

```bash
uv run src/collect_edweek.py sitemaps
uv run src/collect_edweek.py inventory
uv run src/collect_edweek.py select
```

`sitemaps` downloads Education Week's monthly sitemaps once (about 50 minutes, because of the 10-second crawl delay) and saves every article URL to `data/inventory/press/edweek_sitemap_urls.json`. `inventory` filters those URLs by headline tier and saves `data/inventory/press/edweek.json`. `select` screens 5 articles per year, tier by tier in seed-42 order, and saves the original HTML to `data/raw/press/`.

State legislation corpus:

```bash
uv run src/collect_legislation.py inventory
uv run src/collect_legislation.py select
```

`inventory` downloads each state's enacted laws from the Shanker Institute database (about 9 minutes) and saves `data/inventory/legislation/shanker.json`. `select` screens each state's laws from most recent to oldest and saves the first eligible bill's PDF to `data/raw/legislation/`.
