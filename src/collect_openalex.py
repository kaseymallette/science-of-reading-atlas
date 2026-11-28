"""Scholarly research corpus: OpenAlex search, inventory, and seeded selection.

Usage:
    uv run src/collect_openalex.py inventory   # run the 10 searches, save inventories
    uv run src/collect_openalex.py inventory english_learners   # rebuild one group only
    uv run src/collect_openalex.py select      # screen in seeded order until 5 per group

Implements README Sections 1.4-1.7 for the scholarly research corpus.
Optional env: OPENALEX_API_KEY. Required for `select`: OPENAI_API_KEY.
"""

from __future__ import annotations

import json
import os
import re
import sys
from html.parser import HTMLParser
from urllib.parse import urljoin

import pymupdf

from atlas.common import (
    INVENTORY_DIR, RAW_DIR, add_to_manifest, dedupe, http_get, log_decision,
    normalize_url, now_iso, read_log, read_manifest, seeded_order, sha256_bytes,
)

CORPUS = "scholarly"
PER_GROUP = 5
MIN_TEXT_CHARS = 5000
API = "https://api.openalex.org/works"
GRADES = '(kindergarten OR "first grade" OR "second grade" OR "third grade" OR "early elementary")'
FILTERS = (
    "type:article,language:en,from_publication_date:2000-01-01,is_oa:true,"
    "primary_location.source.type:journal,authorships.institutions.country_code:us"
)

# Processed in this order (README 1.4 / 1.5).
GROUPS = [
    ("phonemic_awareness", '"phonemic awareness"'),
    ("phonics", '"phonics"'),
    ("fluency", '"reading fluency"'),
    ("vocabulary", '"vocabulary instruction"'),
    ("reading_comprehension", '"reading comprehension"'),
    ("oral_language", '"oral language"'),
    ("background_knowledge", '("background knowledge" OR "prior knowledge")'),
    ("motivation_engagement", '("reading motivation" OR "reading engagement")'),
    ("writing", '"writing instruction"'),
    ("english_learners",
     '("English learners" OR "English language learners" OR "dual language learners" OR bilingual)'),
]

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


def search(group_query: str) -> list[dict]:
    query = f"{group_query} AND {GRADES}"
    params = {
        "filter": f"title_and_abstract.search:{query},{FILTERS}",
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


def build_inventory(only: list[str] | None = None) -> None:
    out_dir = INVENTORY_DIR / CORPUS
    out_dir.mkdir(parents=True, exist_ok=True)
    for slug, term in GROUPS:
        if only and slug not in only:
            continue
        works = search(term)
        records = []
        for w in works:
            url = w.get("doi") or w["id"]  # DOI URL; OpenAlex work URL if no DOI
            records.append({
                "source_url": normalize_url(url),
                "openalex_id": w["id"],
                "title": w.get("title") or "",
                "date": w.get("publication_date") or "",
                "abstract": abstract_text(w.get("abstract_inverted_index")),
                "pdf_urls": pdf_urls(w),
            })
        records = dedupe(records)
        payload = {
            "corpus": CORPUS,
            "search_group": slug,
            "search_term": term,
            "query": f"{term} AND {GRADES}",
            "filters": FILTERS,
            "search_date": now_iso(),
            "count": len(records),
            "records": records,
        }
        (out_dir / f"{slug}.json").write_text(json.dumps(payload, indent=1, ensure_ascii=False))
        print(f"{slug:24s} {len(records):5d} records")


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


def select() -> None:
    from atlas.screen import screen  # needs OPENAI_API_KEY

    log = [r for r in read_log() if r["corpus"] == CORPUS]
    logged = {(r["stratum"], r["source_url"]) for r in log}
    first_decision: dict[str, dict] = {}
    for r in log:
        first_decision.setdefault(r["source_url"], r)
    manifest = [r for r in read_manifest() if r["corpus"] == CORPUS]
    selected_urls = {r["source_url"] for r in manifest}
    next_id = len(manifest) + 1

    for slug, _ in GROUPS:
        inv = json.loads((INVENTORY_DIR / CORPUS / f"{slug}.json").read_text())
        have = sum(1 for r in manifest if r["search_group"] == slug)
        for rank, rec in enumerate(seeded_order(inv["records"]), start=1):
            if have >= PER_GROUP:
                break
            url = rec["source_url"]
            if url in selected_urls:
                continue  # already selected in an earlier search group
            if (slug, url) in logged:
                continue  # already decided in this group on a previous run
            base = {"corpus": CORPUS, "stratum": slug, "rank": rank, "source_url": url,
                    "title": rec["title"]}
            if url in first_decision:
                # Screened in an earlier search group: reuse that decision.
                p = first_decision[url]
                log_decision({**base, "decision": "exclude", "criterion": p["criterion"],
                              "reason": f"Reused decision from {p['stratum']}: {p['reason']}",
                              "model": p["model"]})
                continue
            print(f"{slug:24s} #{rank:<4d} {rec['title'][:60]}", flush=True)
            fetched = fetch_fulltext(rec)
            if fetched is None:
                row = {**base, "decision": "exclude", "criterion": "accessible full text",
                       "reason": "No retrievable PDF with extractable text.", "model": ""}
                log_decision(row)
                first_decision[url] = row
                print(f"{'':24s}       exclude: no PDF", flush=True)
                continue
            text, content = fetched
            snippet = (rec["abstract"] + "\n\n" + text) if rec["abstract"] else text
            result = screen(CORPUS, rec["title"], snippet)
            decision = "include" if result["eligible"] else "exclude"
            row = {**base, "decision": decision, "criterion": result["criterion"],
                   "reason": result["reason"], "model": result["model"]}
            log_decision(row)
            first_decision[url] = row
            if not result["eligible"]:
                print(f"{'':24s}       exclude: {result['criterion']}", flush=True)
                continue
            # Only selected documents are saved, byte-for-byte as downloaded.
            doc_id = f"SCH-{next_id:03d}"
            dest = RAW_DIR / CORPUS / f"{doc_id}.pdf"
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content)
            row = {"doc_id": doc_id, "title": rec["title"], "corpus": CORPUS,
                   "date": rec["date"], "source_url": url, "state": "",
                   "search_group": slug, "file": str(dest.relative_to(RAW_DIR.parent.parent)),
                   "sha256": sha256_bytes(content)}
            add_to_manifest(row)
            manifest.append(row)
            selected_urls.add(url)
            next_id += 1
            have += 1
            print(f"{slug:24s} {have}/{PER_GROUP}  {doc_id}  {rec['title'][:60]}")
        if have < PER_GROUP:
            print(f"{slug:24s} SHORTFALL: {have}/{PER_GROUP} after exhausting inventory")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "inventory":
        build_inventory(sys.argv[2:] or None)  # optionally: inventory <group> ...
    elif cmd == "select":
        select()
    else:
        sys.exit(__doc__)
