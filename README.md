# Science of Reading Atlas

A computational comparative analysis of the semantic representation of the science of reading across scholarly research, popular press, state legislation, and state educational agencies.

## Research Question

How does the semantic representation of the major subject areas of the science of reading vary across different sources of information?

## 1. Data Collection

### 1.1 Corpora

The study consists of four distinct document corpora, with 20 documents per corpus.

| Corpus | Data Source | Documents |
|---|---|---:|
| Scholarly research | OpenAlex | 20 |
| Popular press | Education Week | 20 |
| State legislation | Shanker Institute and LegiScan | 20 |
| State educational agencies | The Reading League Compass | 20 |
| **Total** | | **80** |

The legislative and educational agency corpora will cover the same 10 states, with two documents per state per corpus.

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

### 1.4 Document Selection

Documents will be identified through broad searches concerning reading development and instruction, rather than searches for individual subject areas.

Eligible document candidates will be randomly ordered using seed `42` and screened against the inclusion criteria.

Each document will retain the following metadata:

- Document ID
- Title
- Corpus
- Publication or enactment date
- Source URL
- State, where applicable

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