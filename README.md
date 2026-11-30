# Science of Reading Atlas

A computational comparative analysis of the semantic representation of the science of reading across three domains (scholarly, policy, and popular press), each represented by two corpora: scholarly research and scholarly commentary; state legislation and state educational agency guidance; and trade press and nonprofit education newsrooms.

## Research Question

How does the semantic representation of the major subject areas of the science of reading vary across different sources of information?

## 1. Subject Areas

### 1.1 Theoretical Framework

The study uses a predefined taxonomy informed by two foundational research syntheses:

- National Reading Panel (2000). [Teaching Children to Read](https://www.nichd.nih.gov/publications/pubs/nrp/Pages/report.aspx).
- Duke and Cartwright (2021). [The Science of Reading Progresses: Communicating Advances Beyond the Simple View of Reading](https://doi.org/10.1002/rrq.411).

### 1.2 Subject Taxonomy

The taxonomy consists of 9 subject areas: the five components identified by the National Reading Panel (2000) and four extended areas from Duke and Cartwright (2021).

| Subject Area | Source |
|---|---|
| Phonemic awareness | National Reading Panel (2000) |
| Phonics | National Reading Panel (2000) |
| Fluency | National Reading Panel (2000) |
| Vocabulary | National Reading Panel (2000) |
| Reading comprehension | National Reading Panel (2000) |
| Oral language | Duke and Cartwright (2021) |
| Assessment | Duke and Cartwright (2021) |
| Motivation and engagement | Duke and Cartwright (2021) |
| Writing and spelling | Duke and Cartwright (2021) |

### 1.3 Subject Representation

Each subject area is represented by:

- One subject name.
- One definition quoted word for word from a published source, with its page.

Subject areas 1–5 are defined by the National Reading Panel (2000). Duke and Cartwright (2021) does not define subject areas 6–9, so they are defined by the Institute of Education Sciences practice guides for the primary grades (Gersten et al., 2009; Shanahan et al., 2010; Graham et al., 2012; Foorman et al., 2016). Where a source gives no single-sentence definition (vocabulary, assessment), its descriptive sentences on the subject are quoted. The science of reading itself is defined by Petscher et al. (2020, p. S268), written by reading researchers, and is entry 10; it is scored the same way as the subject areas but is not one of them. The definitions are established before semantic analysis and are listed, with their sources and pages, in [subject_definitions.md](subject_definitions.md).

## 2. Data Collection

### 2.1 Corpora

The study consists of six document corpora in three domains, with 50 documents per corpus. Within each domain, one corpus represents the domain's primary documents and the other represents how the domain interprets or explains them.

| Domain | Corpus | Document IDs | Data Source | Documents |
|---|---|---|---|---:|
| Scholarly | Scholarly research | `SCH` | OpenAlex | 50 |
| Scholarly | Scholarly commentary | `SCC` | OpenAlex, plus researcher-selected articles | 50 |
| Policy | State legislation | `LEG` | Shanker Institute | 50 |
| Policy | State literacy | `LIT` | State department of education literacy plans and guidance | 50 |
| Popular press | Trade press | `PRS` | Education Week | 50 |
| Popular press | Nonprofit education newsrooms | `PNP` | Chalkbeat, The Hechinger Report, The 74 | 50 |
| **Total** | | | | **300** |

The six corpora are the primary unit of comparison (Section 5.4); results are also aggregated by domain.

The legislative and educational agency corpora will cover all 50 U.S. states, with one document per state per corpus. Washington, D.C., and U.S. territories are excluded.

### 2.2 Temporal Scope

Documents published or enacted from January 1, 2000, onward. Scholarly research, scholarly commentary, trade press, and nonprofit newsrooms are limited to 2016 through 2025.

### 2.3 Inclusion Criteria

All documents must:

- Be written in English.
- Concern K–3 reading development or instruction in the United States (scholarly commentary instead concerns the science of reading as it applies to beginning readers, and its authors may be from any country).
- Fall within the specified temporal scope.
- Have accessible full text.

Corpus-specific inclusion and exclusion criteria:

| Corpus | Include | Exclude |
|---|---|---|
| Scholarly research | Peer-reviewed journal articles, either empirical studies or practitioner articles that describe specific reading instruction methods and cite the research evidence for them, mainly about reading instruction or reading development (including the component skills in the subject areas of Section 1.2, and the reading development of bilingual and English language learners) in school or classroom settings, including studies of teacher preparation, knowledge, or professional development for teaching K–3 reading | Editorials, opinion pieces, personal or reflective classroom accounts, tip lists and quick-ideas pieces, brief reports under 8 pages, studies mainly evaluating an app, software, game, or commercial product, dissertations, literature reviews, meta-analyses; conceptual papers that do not describe instructional approaches; neuroscience, brain-imaging, and genetics studies; studies mainly about developmental psychology, cognition, or general child development in which reading is one outcome among others |
| Scholarly commentary | Conceptual, theoretical, review, or commentary articles (including narrative research reviews, position papers, and critiques) whose main subject is the science of reading: its research base, its definition, the debates about it, or its implications for teaching beginning readers (prekindergarten through grade 3), including reading policy and teacher preparation. Authors may be from any country, because commentary is written from the author's own perspective | Empirical studies (these belong to scholarly research), statistical meta-analyses, short editorials, issue introductions, columns, interviews, book reviews, conference abstracts, corrections, dissertations, articles mainly about adolescent or adult reading, articles under 8 pages |
| State legislation | Enacted bills whose primary purpose is reading or literacy (including dyslexia bills), or that contain a named or substantive reading act or part (such as a "Reads Act"), even within a larger bill; reading provisions must apply to K–3 | Failed or pending bills; budget and appropriations bills that only fund programs; bills whose reading provisions are incidental |
| State literacy | One literacy plan or literacy guidance document per state department of education, chosen by hand | Not screened |
| Trade press and nonprofit newsrooms | Reported articles mainly about reading development or instruction in the early or elementary grades, including the preparation or professional development of the teachers who teach them (specific grades need not be named) | Opinion and first-person pieces, advertisements; articles mainly about middle or high school, adult literacy, or education politics; articles mainly about a product, app, media program, company, or fundraising campaign; reposts and roundup briefs of stories already selected |

### 2.4 Search Strategy

Scholarly research, trade press, and nonprofit newsrooms are searched the same way, in three tiers: (1) science of reading: `"science of reading"`; (2) reading: `"reading"`, `"early literacy"`, or teacher education (`"teacher preparation"`, `"teacher education"`, `"teacher knowledge"`, `"professional development"`); (3) subject-area terms: the subject areas in Section 1.2 plus bilingual and English learner terms, which were part of the search when the corpora were collected. Each document belongs to the first tier it matches. State legislation and state educational agency documents are identified through each state's listings.

All searches are run once, and the search date is recorded.

**Scholarly research (OpenAlex).** Searches match titles and abstracts for each publication year from 2016 through 2025. The first tier is `"science of reading"`, with no grade terms, because these articles rarely name grades; K–3 relevance is enforced at screening. The second and third tiers are combined with `kindergarten OR "first grade" OR "second grade" OR "third grade" OR "early elementary" OR "K-3" OR "primary grades" OR "early grades" OR "early literacy" OR "beginning readers" OR "young children" OR "struggling readers" OR "reading intervention" OR "reading interventions"`. The second tier is `"reading"`, `"early literacy"`, or a teacher education term (`"teacher preparation"`, `"teacher education"`, `"teacher knowledge"`, `"professional development"`) together with `"reading"` or `"literacy"`. The third tier is the same subject-area terms used for popular press: `"phonemic awareness"`, `"phonics"`, `"fluency"`, `"reading fluency"`, `"vocabulary"`, `"vocabulary instruction"`, `"comprehension"`, `"reading comprehension"`, `"oral language"`, `"motivation"`, `"reading motivation"`, `"engagement"`, `"reading engagement"`, `"English learners"`, `"English language learners"`, `"dual language learners"`, `"bilingual"`, `"assessment"`, `"reading assessment"`, `"screening"`, `"reading screening"`, `"progress monitoring"`, `"writing"`, `"writing instruction"`, `"spelling instruction"`, or `"spelling"`. Results are filtered to English-language, open-access journal articles with at least one author affiliated with a U.S. institution. Peer review is established from the journal: it must be listed in the Directory of Open Access Journals (DOAJ) or be an OpenAlex core source (journals meeting the CWTS Leiden criteria for peer-reviewed scholarly journals).

**Scholarly commentary (OpenAlex).** Searches match `"science of reading"` in titles and abstracts of English-language journal articles published 2016 through 2025 in peer-reviewed sources (DOAJ or OpenAlex core), with no open-access or country filter.

**Trade press (Education Week).** The inventory consists of Education Week articles from 2016 through 2025 listed in its public sitemap. Headlines are matched, as whole words, against three tiers, and each headline belongs to the first tier it matches: (1) science of reading: `"science of reading"`; (2) reading: `"reading"`, `"early literacy"`, `"teacher preparation"`, `"teacher prep"`, `"teacher education"`, `"teacher knowledge"`, or `"professional development"`; (3) subject-area terms: `"phonemic awareness"`, `"phonics"`, `"fluency"`, `"reading fluency"`, `"vocabulary"`, `"vocabulary instruction"`, `"comprehension"`, `"reading comprehension"`, `"oral language"`, `"motivation"`, `"reading motivation"`, `"engagement"`, `"reading engagement"`, `"English learners"`, `"English language learners"`, `"dual language learners"`, `"bilingual"`, `"assessment"`, `"reading assessment"`, `"screening"`, `"reading screening"`, `"progress monitoring"`, `"writing"`, `"writing instruction"`, `"spelling instruction"`, or `"spelling"`. Subject phrases that contain "reading" also match the first tier, which takes precedence. Education Week's `robots.txt` disallows automated use of its site search, so the sitemap is used instead, and requests are spaced 10 seconds apart per its crawl delay. Opinion pieces, videos, and sponsored content are identified from the article URL. Articles are retrieved without authentication. Articles whose full text cannot be retrieved are excluded under the accessible full text criterion, so the corpus is limited to freely accessible articles.

**Nonprofit education newsrooms (Chalkbeat, The Hechinger Report, The 74).** The inventory consists of every article from 2016 through 2025 listed by the three outlets: Chalkbeat's section sitemaps (publication dates are in the article URL) and the WordPress REST API of The Hechinger Report and The 74 (including The 74's early-childhood section, Zero2Eight). Headline slugs are matched against the same three tiers as Education Week. All three sites allow general crawlers in `robots.txt` and set no crawl delay; requests are spaced 2 seconds (Chalkbeat) or 5 seconds (The Hechinger Report and The 74) apart, with longer pauses when a site returns HTTP 429. Opinion and first-person pieces are identified from the article URL. All three outlets publish without a paywall. Chalkbeat URLs published before 2023 place a numeric story ID before the headline slug; the inventory script did not parse that format, so Chalkbeat candidates in this corpus are from 2023 onward (The Hechinger Report and The 74 cover all years). The 50 selected articles were drawn from this 700-candidate inventory and were kept by the researchers.

**State legislation (Shanker Institute).** Each state's inventory consists of the enacted laws listed for that state in the Albert Shanker Institute's Survey of State Reading Legislation, retrieved from its "State View" sheet on Tableau Public with requests spaced 10 seconds apart per Tableau Public's crawl delay. The bill text used is the PDF linked for each law in the Shanker database.

**State literacy.** One document per state: the state department of education's literacy plan, or where it has none, its closest statewide literacy guidance document (listed in `src/collect_state_literacy.py`). Documents were found by web search and chosen by hand on 2026-11-29; where a state publishes no such document, its web page is used. Documents were not screened. Sites that refused automated requests are read from their Internet Archive snapshots, and every request checks the site's robots.txt. An earlier version of this corpus used each state's teacher reading certification document (still listed in `src/collect_certification.py`). Earlier inventories built from The Reading League Compass and from state literacy pages were dropped; the Compass inventory and its screening decisions are kept in `data/archive/`.

### 2.5 Document Selection

Source URLs are normalized before sorting: scholarly articles use their DOI URL (`https://doi.org/...`); all other URLs use `https`, a lowercase host, no trailing slash, no fragment, and no tracking parameters. Duplicate URLs are removed. Where a corpus uses seeded order, candidates are sorted by normalized source URL, shuffled with their own `random.Random(42)` generator in Python, and screened against the inclusion criteria in that order, without replacement, until the quota is filled.

#### Scholarly Research and Trade Press

**Scholarly research (`SCH`).** 5 eligible articles from each year from 2016 through 2025, for a total of 50. Within each year, candidates are screened in seeded order tier by tier: all science of reading candidates, then all reading candidates, then subject-area candidates. Three articles (`SCH-048` to `SCH-050`) were added by the researchers.

**Trade press (`PRS`).** 5 eligible Education Week articles from each year from 2016 through 2025, for a total of 50. Within each year, candidates are screened in seeded order tier by tier: all science of reading candidates, then all reading candidates, then subject-area candidates. Three articles (`PRS-048` to `PRS-050`) were added by the researchers.

Candidates per year and tier (SOR = science of reading) and selected articles:

| Year | Scholarly SOR | Scholarly Reading | Scholarly articles | Trade press SOR | Trade press Reading | Trade press articles |
|---|---|---|---|---|---|---|
| 2016 | 1 | 122 | 5 | 0 | 72 | 5 |
| 2017 | 1 | 109 | 5 | 0 | 73 | 5 |
| 2018 | 1 | 127 | 5 | 0 | 28 | 5 |
| 2019 | 0 | 123 | 5 | 3 | 32 | 5 |
| 2020 | 4 | 107 | 5 | 6 | 25 | 5 |
| 2021 | 8 | 137 | 5 | 3 | 14 | 5 |
| 2022 | 4 | 128 | 5 | 8 | 25 | 5 |
| 2023 | 7 | 138 | 5 | 14 | 46 | 5 |
| 2024 | 12 | 142 | 5 | 16 | 33 | 5 |
| 2025 | 29 | 158 | 5 | 8 | 44 | 5 |
| Total | | | 50 | | | 50 |

#### Scholarly Commentary and Nonprofit Newsrooms

**Scholarly commentary (`SCC`).** 50 eligible articles from 2016 through 2025, with no per-year quota (the phrase "science of reading" is rare in journals before 2020). Seven articles were selected by the researchers before seeded selection (`SCC-001` to `SCC-007`): five from the *Reading Research Quarterly* science of reading special issue (2020–2021), Reinking et al. (2023), and Castles, Rastle, and Nation (2018). The rest were screened in seeded order. Open-access articles are screened on full text; paywalled articles are screened on their abstract, and those that pass are retrieved manually by the researchers (`data/manual_retrieval_conceptual.csv`) and screened again on full text. One article under the 8-page minimum (Big Waves on the Rocky Shore, 7 pages) was kept as an exception. Wyse et al. (2023) and four further articles (`SCC-047` to `SCC-050`) were added by the researchers.

**Nonprofit newsrooms (`PNP`).** 50 eligible articles from 2016 through 2025, pooled across Chalkbeat, The Hechinger Report, and The 74, with no per-year or per-outlet quota. Candidates are screened in seeded order tier by tier across all years: all science of reading candidates, then all reading candidates. Because coverage grew after 2020, this corpus leans toward recent years. Stories that an outlet republished from another nonprofit newsroom under a Creative Commons license are kept and attributed to the outlet that published them on its site.

Selected articles per year:

| Year | Scholarly commentary | Chalkbeat | The Hechinger Report | The 74 | Nonprofit newsrooms |
|---|---|---|---|---|---|
| 2016 | 1 | 0 | 0 | 0 | 0 |
| 2017 | 0 | 0 | 0 | 0 | 0 |
| 2018 | 1 | 0 | 0 | 0 | 0 |
| 2019 | 0 | 0 | 0 | 0 | 0 |
| 2020 | 12 | 0 | 0 | 1 | 1 |
| 2021 | 15 | 0 | 1 | 3 | 4 |
| 2022 | 2 | 0 | 0 | 1 | 1 |
| 2023 | 7 | 0 | 0 | 14 | 14 |
| 2024 | 3 | 11 | 1 | 8 | 20 |
| 2025 | 9 | 4 | 0 | 6 | 10 |
| Total | 50 | 15 | 2 | 33 | 50 |

#### State Legislation and State Literacy

**State legislation (`LEG`).** One document per state: the most recent eligible enacted legislative document. Each state's inventory is sorted from most recent to oldest by enactment date; laws enacted in the same year are put in seeded order. Hawaii, Massachusetts, and Washington (`LEG-048` to `LEG-050`) were added by the researchers.

**State literacy (`LIT`).** One document per state: the state department of education's literacy plan, or its closest statewide literacy guidance document, chosen by hand (not screened). Indiana, Minnesota, and North Carolina were saved by the researchers because their sites block automated downloads.

Documents per state (50 of 50 states):

| State | Laws in inventory | Selected law | Enacted | Document | State literacy document | Document |
|---|---|---|---|---|---|---|
| Alabama | 13 | HB 430 | 2023 | LEG-001 | Alabama Literacy Act Implementation Guide | LIT-001 |
| Alaska | 1 | HB 114 | 2022 | LEG-002 | Alaska Literacy Blueprint | LIT-002 |
| Arizona | 13 | SB 1502 | 2025 | LEG-003 | Arizona State Literacy Instruction Plan (2024) | LIT-003 |
| Arkansas | 17 | SB 206 | 2025 | LEG-004 | Arkansas District Literacy Plan Improvement and Requirements (2021) | LIT-004 |
| California | 19 | SB 101 | 2025 | LEG-005 | California Comprehensive State Literacy Plan | LIT-005 |
| Colorado | 16 | SB 25-200 | 2025 | LEG-006 | Colorado Literacy | LIT-006 |
| Connecticut | 14 | SB 14 | 2024 | LEG-007 | Connecticut's K-3 Literacy Strategy | LIT-007 |
| Delaware | 9 | HB 304 | 2022 | LEG-008 | Delaware Early Literacy Plan 2025-2028 | LIT-008 |
| Florida | 30 | CS/CS/HB 1255 | 2025 | LEG-009 | Florida Literacy Policy and Initiatives | LIT-009 |
| Georgia | 9 | HB 307 | 2025 | LEG-010 | Georgia Unified Literacy Plan (SBOE Rule 160-4-2-.40) | LIT-010 |
| Hawaii | 0 | HB 1891 | 2026 | LEG-050 | Hawaii Comprehensive Literacy State Development Plan | LIT-011 |
| Idaho | 10 | S 1069 | 2025 | LEG-011 | 2026 Idaho Comprehensive Literacy Plan | LIT-012 |
| Illinois | 11 | SB 1672 | 2025 | LEG-012 | Illinois Comprehensive Literacy Plan (2024) | LIT-013 |
| Indiana | 19 | SB 0358 | 2025 | LEG-013 | Indiana's Priorities for Early Literacy | LIT-014 |
| Iowa | 9 | HF 2545 | 2024 | LEG-014 | Iowa Comprehensive State Literacy Plan Brief 2024-2032 | LIT-015 |
| Kansas | 7 | HB 438 | 2024 | LEG-015 | Kansas Education Framework for Literacy | LIT-016 |
| Kentucky | 15 | HB 240 | 2025 | LEG-016 | Fulfilling the KyMTSS Vision of Equitable Literacy Access | LIT-017 |
| Louisiana | 22 | SB 336 | 2024 | LEG-017 | Louisiana Comprehensive Literacy Plan | LIT-018 |
| Maine | 2 | HP 981 | 2023 | LEG-018 | Maine State Literacy Action Plan (2025) | LIT-019 |
| Maryland | 7 | HB 0475 | 2024 | LEG-019 | Maryland Comprehensive Literacy Policy | LIT-020 |
| Massachusetts | 2 | H 4227 | 2025 | LEG-048 | Massachusetts Early Literacy Screening Guidance | LIT-021 |
| Michigan | 15 | SB 0567 | 2024 | LEG-020 | Michigan Science of Reading Professional Learning Statewide Implementation Plan | LIT-022 |
| Minnesota | 8 | HF 5 | 2025 | LEG-021 | Minnesota READ Act K-3 Screening Tool Review Criteria | LIT-023 |
| Mississippi | 10 | SB 2681 | 2024 | LEG-022 | Mississippi Comprehensive Literacy Plan | LIT-024 |
| Missouri | 9 | MO SB 68 | 2025 | LEG-023 | Missouri Comprehensive Literacy Guidance | LIT-025 |
| Montana | 3 | HB 338 | 2025 | LEG-024 | Montana Comprehensive Literacy Project Narrative | LIT-026 |
| Nebraska | 5 | LB 1284 | 2024 | LEG-025 | Nebraska Literacy Project Plan and Overview | LIT-027 |
| Nevada | 12 | SB 460 | 2025 | LEG-026 | Nevada Department of Education Announces Release of Revised State Literacy Plan | LIT-028 |
| New Hampshire | 2 | HB 1015 | 2024 | LEG-027 | New Hampshire Technical Advisory: HB 1015 Literacy | LIT-029 |
| New Jersey | 1 | A 2288 | 2024 | LEG-028 | New Jersey Literacy Framework | LIT-030 |
| New Mexico | 8 | HB 156 | 2025 | LEG-029 | New Mexico Statewide Literacy Framework (2026) | LIT-031 |
| New York | 4 | A.2687 | 2025 | LEG-030 | New York State Literacy Initiative: Science of Reading: What Is It? (Brief 1 of 7) | LIT-032 |
| North Carolina | 6 | SB 387 | 2021 | LEG-031 | North Carolina 2026-27 Comprehensive Plan for Reading Achievement | LIT-033 |
| North Dakota | 4 | HB 1231 | 2023 | LEG-032 | North Dakota Comprehensive Literacy State Development Application Narrative | LIT-034 |
| Ohio | 10 | HB 101 | 2024 | LEG-033 | Ohio's Plan to Raise Literacy Achievement | LIT-035 |
| Oklahoma | 13 | SB 841 | 2025 | LEG-034 | Oklahoma Literacy for All Comprehensive Literacy Plan (2024) | LIT-036 |
| Oregon | 4 | SB 141 | 2025 | LEG-035 | Oregon's Early Literacy Framework (2023) | LIT-037 |
| Pennsylvania | 4 | SB 801 | 2024 | LEG-036 | Pennsylvania State Literacy Plan | LIT-038 |
| Rhode Island | 3 | HB 7164 | 2022 | LEG-037 | Rhode Island Comprehensive Literacy Guidance | LIT-039 |
| South Carolina | 3 | SB 0418 | 2024 | LEG-038 | South Carolina State Reading Plan 2024-2025 | LIT-040 |
| South Dakota | 1 | HB 1175 | 2020 | LEG-039 | South Dakota Literacy Framework | LIT-041 |
| Tennessee | 5 | SB 2163 | 2022 | LEG-040 | Tennessee's Commitment to Early Literacy | LIT-042 |
| Texas | 12 | HB 3928 | 2023 | LEG-041 | 2025 Texas State Literacy Plan | LIT-043 |
| Utah | 21 | HB 76 | 2025 | LEG-042 | Utah Early Literacy Handbook | LIT-044 |
| Vermont | 3 | HB 480 | 2025 | LEG-043 | Vermont Review and Recommendations for Universal Reading Screeners (2025) | LIT-045 |
| Virginia | 35 | SB 955 | 2025 | LEG-044 | Virginia Literacy Updates | LIT-046 |
| Washington | 6 | SB 5167 | 2025 | LEG-049 | Washington State Literacy Framework K-6 (2026) | LIT-047 |
| West Virginia | 3 | HB 5158 | 2024 | LEG-045 | West Virginia Policy Brief: Science of Reading | LIT-048 |
| Wisconsin | 5 | SB 45 | 2025 | LEG-046 | Wisconsin Act 20 Early Literacy Remediation Plan Toolkit | LIT-049 |
| Wyoming | 3 | SF 0013 | 2025 | LEG-047 | Wyoming K-3 Literacy Guidance Framework (2024) | LIT-050 |

### 2.6 Screening

Criteria that can be verified from source metadata (document type, language, date, open-access status, enactment status, and state) are checked automatically.

For scholarly research, accessible full text means a PDF of at least 8 pages that yields at least 5,000 characters of extractable text and can be retrieved from, in order: a PDF link listed in OpenAlex; a PDF link declared (`citation_pdf_url`) on an open-access landing page or DOI page listed in OpenAlex; or ERIC, for a record with an exactly matching title. Articles available only as HTML are excluded.

For scholarly commentary, accessible full text means a PDF of at least 8 pages, retrieved as for scholarly research or obtained by the researchers.

For trade press and nonprofit newsrooms, accessible full text means the article page yields at least 2,000 characters of extracted text without authentication.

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

Non-content elements are identified as follows:

- **Headers, footers, and watermarks (PDF):** text blocks under 400 characters that recur, ignoring digits, on at least 3 pages and 25% of a document's pages.
- **Page and line numbers (PDF):** lines consisting only of a number or Roman numeral (optionally "Page n of m").
- **Bibliographies (scholarly research and commentary):** the reference list, starting at the first References, Works Cited, Literature Cited, or Bibliography heading after the first 25% of the text (or, without a heading, at the final run of reference entries) and ending before an appendix or the next paragraph of prose; reference entries left at the end of the text by two-column page layouts are also removed. Appendices are kept.
- **Web boilerplate (HTML):** Trafilatura removes navigation and advertisements; paragraphs that recur in 3 or more documents of the same corpus, and newsletter sign-up, "Related," and partner-network notices, are also removed.

Text is normalized to Unicode NFKC, with soft hyphens and zero-width characters removed. PDF words hyphenated across lines are rejoined, and a text block that continues a sentence from the previous block is joined to it.

Per-document extraction statistics are recorded in `data/text_extraction.csv`.

### 3.2 Passage Segmentation

Divide each document into sequential, non-overlapping passages using sentence-aware token windows.

- Maximum passage length: 250 content tokens.
- Tokenizer: embedding model tokenizer.
- Overlap: 0 tokens.
- Preserve complete sentences where possible.
- Split sentences exceeding the maximum token length.

Each passage retains its document ID, passage ID, sequence number, source-text offsets, token count, and extracted text.

Sentences are identified with pySBD within each paragraph, and passages are packed greedily with whole sentences. Token counts exclude the tokenizer's special tokens (`[CLS]`, `[SEP]`). The 300 documents yield 20,045 passages:

| Corpus | Passages |
|---|---:|
| Scholarly research (`SCH`) | 2,394 |
| Scholarly commentary (`SCC`) | 2,622 |
| State legislation (`LEG`) | 9,782 |
| State literacy (`LIT`) | 4,530 |
| Trade press (`PRS`) | 359 |
| Nonprofit newsrooms (`PNP`) | 358 |
| **Total** | **20,045** |

Extracted texts (`data/text/`) and passages (`data/passages.csv`) contain the source documents' text and are not committed to the repository.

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

Generate one embedding per subject area and one for the science of reading definition, producing 10 embeddings.

### 4.3 Passage Embeddings

Generate one embedding per document passage using the same model and encoding procedure.

L2-normalize all subject and passage embeddings.

Subject names and definitions are read from the numbered sections of `subject_definitions.md`. Embeddings are computed on CPU in batches of 64, and the model revision used is recorded in `data/embeddings/model.json`. Embedding matrices (`data/embeddings/`) are not committed to the repository.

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

Each passage receives 9 independent similarity scores. Subject areas are not mutually exclusive, and scores are not normalized to sum to one.

Cosine similarity measures semantic relatedness to the expert-defined subject areas. It does not establish subject presence, factual agreement, or causal transmission.

### 5.3 Output

The pipeline produces a passage-level similarity matrix containing one row per passage and one similarity score per subject area, with passage identifiers linking each observation to its original document.

Each document's score for a subject area is the mean of its passages' scores, so every document counts once regardless of its length.

### 5.4 Comparison

The primary comparison is across the six corpora: each corpus's distribution of document scores (50 documents per corpus) for each of the 9 subject areas is compared with every other corpus. Each corpus is kept separate in all analyses, so differences within a domain (for example, scholarly research versus scholarly commentary) remain visible.

Results are also aggregated to the three domains (scholarly, policy, popular press) by pooling each domain's two corpora (100 documents per domain), to compare domains with each other. Document scores are also reported one document at a time for close reading.

### 5.5 Results

`src/similarity.py` writes:

- `data/similarity/passage_similarity.csv`: the passage-level matrix (20,045 rows).
- `data/similarity/document_similarity.csv`: each document's score per subject area, with its title, date, state, number of passages, and highest-scoring subject area (300 rows).
- `data/similarity/corpus_summary.csv` and `data/similarity/domain_summary.csv`: for each corpus and each domain, the distribution of document scores per subject area (number of documents, mean, standard deviation, minimum, quartiles, and maximum).
- `data/similarity/corpus_pairs.csv`: the difference in mean and median document score between every pair of corpora for each subject area.
- [document_report.md](document_report.md): every document's scores, by corpus, with its highest and lowest subject area and the corpus mean.

Mean document score by corpus and subject area:

| Subject area | `SCH` | `SCC` | `LEG` | `LIT` | `PRS` | `PNP` |
|---|---:|---:|---:|---:|---:|---:|
| Phonemic Awareness | 0.568 | 0.585 | 0.489 | 0.539 | 0.533 | 0.513 |
| Phonics | 0.638 | 0.672 | 0.564 | 0.622 | 0.644 | 0.631 |
| Fluency | 0.642 | 0.669 | 0.543 | 0.609 | 0.628 | 0.615 |
| Vocabulary | 0.612 | 0.632 | 0.509 | 0.565 | 0.589 | 0.558 |
| Reading Comprehension | 0.598 | 0.624 | 0.518 | 0.569 | 0.581 | 0.562 |
| Oral Language | 0.565 | 0.587 | 0.494 | 0.543 | 0.536 | 0.522 |
| Assessment | 0.645 | 0.638 | 0.604 | 0.651 | 0.635 | 0.613 |
| Motivation and Engagement | 0.606 | 0.629 | 0.524 | 0.595 | 0.595 | 0.569 |
| Writing and Spelling | 0.584 | 0.612 | 0.513 | 0.557 | 0.551 | 0.526 |
| *Science of Reading (Petscher et al., 2020)* | 0.608 | 0.648 | 0.534 | 0.596 | 0.614 | 0.604 |

The science of reading score is not a subject area, so it is not counted as a document's highest or lowest subject area.

## 6. Definitions of the Science of Reading

### 6.1 Mentions

Every sentence in every document that contains "science of reading" (case-insensitive, with or without hyphens) is extracted with its document and character offset.

### 6.2 Definitions

A mention counts as a definition when the sentence says what the science of reading is:
- the phrase is the subject of a defining verb ("means", "refers to", "is defined as", "is a/an/the/not …");
- the phrase is followed by an appositive (", which is …", "— a body of research …");
- the phrase is preceded by "define(s) … as", "describe(s) … as", "known as", or "referred to as".

A definition ending in a colon keeps the list that follows it.

### 6.3 Mapping

Each definition is mapped two ways:
- **Named terms:** whether the definition names each of the 9 subject areas, and recurring framing terms (body of research, evidence-based, interdisciplinary, brain and cognitive science, explicit and systematic, structured literacy, simple view of reading, reading rope, three-cueing, not a program).
- **Similarity:** cosine similarity of the definition to each subject-area definition, with the same model and subject embeddings as Section 5.

A document names a term if any of its definitions names it, and its similarity is the mean over its definitions, so every document counts once.

### 6.4 Results

| Corpus | Documents mentioning | Documents defining |
|---|---:|---:|
| Scholarly research | 8 | 3 |
| Scholarly commentary | 48 | 18 |
| State legislation | 20 | 7 |
| State literacy | 39 | 22 |
| Trade press | 27 | 4 |
| Nonprofit newsrooms | 46 | 15 |

Outputs (`data/sor/`):
- `document_summary.csv`: per document, mention counts, mentions per 10,000 words, number of definitions, terms named, and similarity to each subject area.
- `corpus_summary.csv`: per corpus, documents mentioning and defining the science of reading, share of defining documents naming each term, and mean similarity.
- `mentions.csv` and `definitions_report.md`: every mention and every definition, quoted. These contain document text and are not committed.

Mean document similarity to the science of reading definition (Petscher et al., 2020), for documents that use the phrase and documents that do not:

| Corpus | Use the phrase | Score | Do not use it | Score |
|---|---:|---:|---:|---:|
| Scholarly research | 8 | 0.603 | 42 | 0.609 |
| Scholarly commentary | 48 | 0.648 | 2 | 0.634 |
| State legislation | 20 | 0.547 | 30 | 0.526 |
| State literacy | 39 | 0.603 | 11 | 0.569 |
| Trade press | 27 | 0.628 | 23 | 0.598 |
| Nonprofit newsrooms | 46 | 0.606 | 4 | 0.572 |

### 6.5 The Word Versus the Definition

`src/sor_word_vs_definition.py` separates three measures for each document:
- **Word use:** how often the phrase "science of reading" appears, per 10,000 words.
- **Word similarity:** mean similarity of the document's passages to the bare phrase "Science of Reading", embedded with no definition.
- **Definition similarity:** mean similarity of the document's passages to the Petscher et al. (2020) definition.

It also compares, within documents that use the phrase, the definition similarity of passages that use it and passages that do not. Each document counts once.

| Corpus | Documents using the word | Word use per 10,000 words | Word similarity | Definition similarity | Definition similarity: passages using the word | Definition similarity: passages not using it | Correlation of word use and definition similarity |
|---|---:|---:|---:|---:|---:|---:|---:|
| Scholarly research | 8 | 1.3 | 0.641 | 0.608 | 0.656 | 0.597 | 0.02 |
| Scholarly commentary | 48 | 17.1 | 0.678 | 0.648 | 0.695 | 0.638 | 0.42 |
| State legislation | 20 | 7.4 | 0.538 | 0.534 | 0.618 | 0.531 | 0.25 |
| State literacy | 39 | 24.2 | 0.607 | 0.596 | 0.648 | 0.591 | 0.61 |
| Trade press | 27 | 13.9 | 0.646 | 0.614 | 0.659 | 0.613 | 0.41 |
| Nonprofit newsrooms | 46 | 70.4 | 0.636 | 0.604 | 0.632 | 0.558 | 0.34 |

Outputs: `data/sor/word_vs_definition_documents.csv` (one row per document) and `data/sor/word_vs_definition_corpus.csv` (one row per corpus, including the correlation of word similarity and definition similarity).

### 6.6 Limits

The scholarly research corpus excludes literature reviews and meta-analyses (Section 2.3), and the scholarly commentary corpus excludes statistical meta-analyses, so research syntheses are not represented in either corpus.

## Status

| Step | Status |
|---|---|
| Subject areas (Section 1) | Complete |
| Data collection (Section 2) | Complete: 300 documents, 50 per corpus (2026-11-29) |
| Text processing (Section 3) | Complete: 20,045 passages (2026-11-29) |
| Embeddings (Section 4) | Complete: 20,045 passage embeddings; 9 subject and 1 science of reading embeddings (2026-11-30) |
| Semantic similarity (Section 5) | Complete: document-level scores and corpus and domain summaries (2026-11-29) |
| Science of reading definitions (Section 6) | Complete: 2,078 mentions, 107 definitions in 69 documents (2026-11-29) |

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

Scholarly commentary corpus:

```bash
uv run src/collect_conceptual.py inventory
uv run src/collect_conceptual.py researcher
uv run src/collect_conceptual.py select
```

`inventory` runs the OpenAlex search and saves `data/inventory/scholarly_conceptual/openalex.json`. `researcher` adds the seven researcher-selected articles from PDFs in `data/manual/scholarly/`. `select` screens the remaining candidates in seed-42 order, saves open-access PDFs to `data/raw/scholarly_conceptual/`, and lists paywalled candidates that pass abstract screening in `data/manual_retrieval_conceptual.csv`.

Trade press corpus:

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

Nonprofit newsrooms corpus:

```bash
uv run src/collect_newsrooms.py urls chalkbeat
uv run src/collect_newsrooms.py urls hechinger
uv run src/collect_newsrooms.py urls the74
uv run src/collect_newsrooms.py inventory
uv run src/collect_newsrooms.py select
```

`urls` lists every 2016–2025 article from one outlet (resumable; the three can run at the same time) and saves `data/inventory/press_nonprofit/urls_<outlet>.json`. `inventory` filters those by headline tier and saves `data/inventory/press_nonprofit/inventory.json`. `select` screens 50 articles across all years, tier by tier in seed-42 order, and saves the original HTML to `data/raw/press_nonprofit/`.

State literacy corpus:

```bash
uv run src/collect_state_literacy.py
```

Downloads each state's literacy document to `data/raw/state_literacy/` (if not already there) and adds it to the manifest as LIT-001 to LIT-050.

Text processing:

```bash
uv run src/extract_text.py
uv run src/segment.py
```

`extract_text.py` extracts the text of every document in the manifest to `data/text/<doc_id>.txt` and writes `data/text_extraction.csv`. `segment.py` splits the texts into passages and writes `data/passages.csv` (the first run downloads the `BAAI/bge-small-en-v1.5` tokenizer from Hugging Face).

Embeddings:

```bash
uv run src/embed.py passages
uv run src/embed.py subjects
```

`passages` encodes every passage in `data/passages.csv` and saves `data/embeddings/passages.npy` (one row per passage, in the order of `passage_ids.txt`). `subjects` encodes each `Subject name: Subject definition` from `subject_definitions.md` and saves `data/embeddings/subjects.npy`; it stops if any definition is blank.

Semantic similarity:

```bash
uv run src/similarity.py
```

Computes `S = P @ Q.T` from the saved embeddings, averages each document's passages, and writes the passage and document matrices and the corpus, domain, and corpus-pair summaries to `data/similarity/`, and the per-document report to `document_report.md`.

Science of reading definitions:

```bash
uv run src/sor_definitions.py
```

Extracts every mention of "science of reading" from `data/text/`, flags definitions, maps them to the subject areas and framing terms, and writes `data/sor/`.

The word versus the definition:

```bash
uv run src/sor_word_vs_definition.py
```

Compares how often each document uses the phrase "science of reading" with how closely its passages match the bare phrase and the Petscher et al. (2020) definition, and writes `data/sor/word_vs_definition_*.csv`.
