"""Scholarly research corpus: OpenAlex search, inventory, and seeded selection.

Usage:
    uv run src/collect_openalex.py inventory              # search OpenAlex by year and tier
    uv run src/collect_openalex.py select                 # 5 per year, 2016-2025, tier by tier
    uv run src/collect_openalex.py select 2016 reading    # one year, one tier only

Implements README Sections 2.4-2.7 for the scholarly research corpus.
Optional env: OPENALEX_API_KEY. Required for `select`: OPENAI_API_KEY.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from html.parser import HTMLParser
from urllib.parse import urljoin

import pymupdf

from atlas.common import (
    INVENTORY_DIR, RAW_DIR, ROOT, add_to_manifest, http_get, log_decision,
    normalize_url, now_iso, read_log, read_manifest, seeded_order, sha256_bytes,
)

CORPUS = "scholarly"
YEARS = [str(y) for y in range(2016, 2026)]
PER_YEAR = 5
MIN_TEXT_CHARS = 5000
MIN_PAGES = 8  # excludes brief reports and short notes
API = "https://api.openalex.org/works"
GRADES = ('(kindergarten OR "first grade" OR "second grade" OR "third grade" OR "early elementary" '
          'OR "K-3" OR "primary grades" OR "early grades" OR "early literacy" '
          'OR "beginning readers" OR "young children" OR "struggling readers" '
          'OR "reading intervention" OR "reading interventions")')
FILTERS = (
    "type:article,language:en,from_publication_date:2000-01-01,is_oa:true,"
    "primary_location.source.type:journal,authorships.institutions.country_code:us"
)
# Peer review: the journal is listed in DOAJ or is an OpenAlex core source (CWTS).
# OpenAlex cannot OR across fields, so each search runs once per list and is merged.
PEER_REVIEW = ["primary_location.source.is_in_doaj:true", "primary_location.source.is_core:true"]

# README 2.4-2.5: within each year, "science of reading" articles are screened first, then
# "reading", "early literacy", or teacher education, then the subject areas (same words as collect_edweek.py).
# Each article belongs to the first tier it matches.
SOR = '"science of reading"'
TEACHER_ED = ["teacher preparation", "teacher education", "teacher knowledge",
              "professional development"]
# Teacher education terms count only together with reading or literacy.
READING = ('("reading" OR "early literacy" OR ((' + " OR ".join(f'"{t}"' for t in TEACHER_ED)
           + ') AND ("reading" OR "literacy")))')
SUBJECT_TERMS = [
    "phonemic awareness", "phonics", "fluency", "reading fluency", "vocabulary",
    "vocabulary instruction", "comprehension", "reading comprehension", "oral language",
    "motivation", "reading motivation", "engagement", "reading engagement", "English learners",
    "English language learners", "dual language learners", "bilingual", "assessment",
    "reading assessment", "screening", "reading screening", "progress monitoring", "writing",
    "writing instruction", "spelling instruction", "spelling",
]
SUBJECTS = "(" + " OR ".join(f'"{t}"' for t in SUBJECT_TERMS) + ")"
TIERS = [
    # "science of reading" papers rarely name grades; K-3 is enforced at screening.
    ("science_of_reading", SOR),
    ("reading", f"{READING} AND {GRADES} NOT {SOR}"),
    ("subjects", f"{SUBJECTS} AND {GRADES} NOT {READING} NOT {SOR}"),
]
INVENTORY = INVENTORY_DIR / CORPUS / "openalex.json"

SELECT_FIELDS = "id,doi,title,publication_date,abstract_inverted_index,best_oa_location,locations"


def abstract_text(inverted: dict | None) -> str:
    if not inverted:
        return ""
    positions = [(i, word) for word, idxs in inverted.items() for i in idxs]
    return " ".join(word for _, word in sorted(positions))


def pdf_urls(work: dict) -> list[str]:
    urls = []
    best = work.get("best_oa_location") or {}
    for loc in [best, *(work.get("locations") or [])]:
        url = (loc or {}).get("pdf_url")
        if url and url not in urls:
            urls.append(url)
    return urls


def search(query: str, year: str) -> list[dict]:
    works, seen = [], set()
    for peer in PEER_REVIEW:
        for w in _search(query, year, peer):
            if w["id"] not in seen:
                seen.add(w["id"])
                works.append(w)
    return works


def _search(query: str, year: str, peer: str) -> list[dict]:
    params = {
        "filter": f"title_and_abstract.search:{query},{FILTERS},{peer},publication_year:{year}",
        "per_page": 200,
        "page": 1,
        "select": SELECT_FIELDS,
    }
    if key := os.environ.get("OPENALEX_API_KEY"):
        params["api_key"] = key
    works = []
    while True:  # page-based paging (cursor paging requires an API key)
        resp = http_get(API, params=params)
        resp.raise_for_status()
        data = resp.json()
        works.extend(data["results"])
        if not data["results"] or len(works) >= data["meta"]["count"]:
            return works
        params["page"] += 1
        time.sleep(1)


def build_inventory() -> None:
    records, seen = [], set()
    for year in YEARS:
        for tier, query in TIERS:
            works = search(query, year)
            time.sleep(1)  # OpenAlex rate limits bursts
            n = 0
            for w in works:
                url = normalize_url(w.get("doi") or w["id"])  # DOI URL; OpenAlex URL if no DOI
                if url in seen:
                    continue
                seen.add(url)
                n += 1
                records.append({
                    "source_url": url,
                    "openalex_id": w["id"],
                    "title": w.get("title") or "",
                    "date": w.get("publication_date") or "",
                    "year": year,
                    "tier": tier,
                    "abstract": abstract_text(w.get("abstract_inverted_index")),
                    "pdf_urls": pdf_urls(w),
                })
            print(f"{year} {tier:9s} {n:4d}", flush=True)
    INVENTORY.parent.mkdir(parents=True, exist_ok=True)
    INVENTORY.write_text(json.dumps({
        "corpus": CORPUS, "years": YEARS, "tiers": dict(TIERS), "filters": FILTERS,
        "peer_review": " OR ".join(PEER_REVIEW),
        "search_date": now_iso(), "count": len(records), "records": records,
    }, indent=1, ensure_ascii=False))
    print(f"{len(records)} records")


class _PdfMetaParser(HTMLParser):
    """Collect <meta name="citation_pdf_url" content="..."> values."""

    def __init__(self):
        super().__init__()
        self.urls: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "meta":
            a = {k.lower(): (v or "") for k, v in attrs}
            name = a.get("name", "").lower()
            if name in {"citation_pdf_url", "bepress_citation_pdf_url"} and a.get("content"):
                self.urls.append(a["content"].strip())


def landing_pages(record: dict) -> list[str]:
    """Open-access landing pages listed in OpenAlex for this work, plus its DOI."""
    pages = []
    params = {"select": "best_oa_location,locations"}
    if key := os.environ.get("OPENALEX_API_KEY"):
        params["api_key"] = key
    try:
        work = http_get(record["openalex_id"].replace("https://openalex.org/", API + "/"),
                        params=params, timeout=(10, 30), retries=2).json()
    except Exception:
        work = {}
    for loc in [work.get("best_oa_location"), *(work.get("locations") or [])]:
        if loc and loc.get("is_oa") and loc.get("landing_page_url"):
            pages.append(loc["landing_page_url"])
    if record["source_url"].startswith("https://doi.org/"):
        pages.append(record["source_url"])
    return list(dict.fromkeys(pages))


def pdf_from_landing_page(page_url: str) -> list[str]:
    """PDF links declared on a landing page via citation_pdf_url."""
    try:
        resp = http_get(page_url, timeout=(10, 30), retries=1)
    except Exception:
        return []
    if resp.status_code != 200 or "html" not in resp.headers.get("Content-Type", ""):
        return []
    parser = _PdfMetaParser()
    try:
        parser.feed(resp.text)
    except Exception:
        return []
    return [urljoin(resp.url, u) for u in parser.urls]


ERIC_API = "https://api.ies.ed.gov/eric/"


def _norm_title(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()


def eric_pdfs(record: dict) -> list[str]:
    """Free full-text PDFs in ERIC for a record whose title matches exactly."""
    title = _norm_title(record["title"])
    if not title:
        return []
    try:
        resp = http_get(ERIC_API, params={"search": f'title:"{title[:150]}"', "format": "json",
                                          "fields": "id,title,e_fulltextauth", "rows": 5},
                        timeout=(10, 30), retries=2)
        docs = resp.json()["response"]["docs"]
    except Exception:
        return []
    return [f"https://files.eric.ed.gov/fulltext/{d['id']}.pdf" for d in docs
            if str(d.get("e_fulltextauth")) == "1" and _norm_title(d.get("title", "")) == title]


def try_pdf(url: str) -> tuple[str, bytes] | None:
    try:
        resp = http_get(url, timeout=(10, 30), retries=2)
    except Exception:
        return None
    if resp.status_code != 200 or not resp.content.startswith(b"%PDF"):
        return None
    try:
        with pymupdf.open(stream=resp.content, filetype="pdf") as doc:
            text = "\n".join(page.get_text() for page in doc)
    except Exception:
        return None
    if len(text.strip()) >= MIN_TEXT_CHARS:
        return text, resp.content
    return None


def fetch_fulltext(record: dict) -> tuple[str, bytes] | None:
    """Download the first retrievable PDF; return (extracted text, original
    downloaded bytes) or None. Nothing is written to disk here.

    Tries, in order: PDF links listed in OpenAlex; PDF links declared
    (citation_pdf_url) on the work's open-access landing pages and DOI page;
    ERIC full text for an exact title match."""
    tried: set[str] = set()
    for url in record["pdf_urls"]:
        tried.add(url)
        if got := try_pdf(url):
            return got
    for page in landing_pages(record):
        for url in pdf_from_landing_page(page):
            if url in tried:
                continue
            tried.add(url)
            if got := try_pdf(url):
                return got
    for url in eric_pdfs(record):
        if url not in tried and (got := try_pdf(url)):
            return got
    return None


def select(only_year: str | None = None, only_tier: str | None = None) -> None:
    from atlas.screen import screen  # needs OPENAI_API_KEY

    inv = json.loads(INVENTORY.read_text())
    logged = {r["source_url"] for r in read_log() if r["corpus"] == CORPUS}
    manifest = [r for r in read_manifest() if r["corpus"] == CORPUS]
    next_id = max((int(r["doc_id"].split("-")[1]) for r in manifest), default=0) + 1
    for year in YEARS:
        if only_year and year != only_year:
            continue
        have = sum(1 for r in manifest if r["date"][:4] == year)
        ordered = []
        for tier, _ in TIERS:
            if only_tier and tier != only_tier:
                continue
            ordered += seeded_order([r for r in inv["records"]
                                     if r["year"] == year and r["tier"] == tier])
        print(f"== {year}: {len(ordered)} candidates, {have} already selected", flush=True)
        for rank, rec in enumerate(ordered, start=1):
            if have >= PER_YEAR:
                break
            url = rec["source_url"]
            if url in logged:
                continue
            base = {"corpus": CORPUS, "stratum": year, "rank": rank, "source_url": url,
                    "title": rec["title"]}
            print(f"#{rank:<4d} [{rec['tier']}] {rec['title'][:60]}", flush=True)
            fetched = fetch_fulltext(rec)
            if fetched is None:
                log_decision({**base, "decision": "exclude", "criterion": "accessible full text",
                              "reason": "No retrievable PDF with extractable text.", "model": ""})
                print("       exclude: no PDF", flush=True)
                continue
            text, content = fetched
            with pymupdf.open(stream=content, filetype="pdf") as doc:
                pages = doc.page_count
            if pages < MIN_PAGES:
                log_decision({**base, "decision": "exclude", "criterion": "length",
                              "reason": f"Article PDF has {pages} pages (minimum {MIN_PAGES}).",
                              "model": ""})
                print(f"       exclude: {pages} pages", flush=True)
                continue
            snippet = (rec["abstract"] + "\n\n" + text) if rec["abstract"] else text
            result = screen(CORPUS, rec["title"], snippet)
            decision = "include" if result["eligible"] else "exclude"
            log_decision({**base, "decision": decision, "criterion": result["criterion"],
                          "reason": result["reason"], "model": result["model"]})
            if not result["eligible"]:
                print(f"       exclude: {result['criterion']}", flush=True)
                continue
            # Only selected documents are saved, byte-for-byte as downloaded.
            doc_id = f"SCH-{next_id:03d}"
            dest = RAW_DIR / CORPUS / f"{doc_id}.pdf"
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content)
            row = {"doc_id": doc_id, "title": rec["title"], "corpus": CORPUS,
                   "date": rec["date"], "source_url": url, "state": "",
                   "search_group": rec["tier"], "file": str(dest.relative_to(ROOT)),
                   "sha256": sha256_bytes(content)}
            add_to_manifest(row)
            manifest.append(row)
            next_id += 1
            have += 1
            print(f"{year} {have}/{PER_YEAR}  {doc_id}  [{rec['tier']}]  {rec['title'][:60]}",
                  flush=True)
        if have < PER_YEAR and only_tier:
            print(f"{year} {only_tier} tier done: {have}/{PER_YEAR}", flush=True)
        elif have < PER_YEAR:
            print(f"{year} SHORTFALL: {have}/{PER_YEAR} after exhausting inventory", flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "inventory":
        build_inventory()
    elif cmd == "select":  # optional: select <year> <tier>, e.g. select 2016 reading
        select(*(sys.argv[2:4]))
    else:
        sys.exit(__doc__)
