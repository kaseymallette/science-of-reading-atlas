"""Conceptual supplement to the scholarly corpus (README 2.8): commentary, review, and
theoretical articles on the science of reading, 2016-2025, authors from any country.

Usage:
    uv run src/collect_conceptual.py inventory   # OpenAlex search, all access (free)
    uv run src/collect_conceptual.py researcher  # add the researcher-selected articles
    uv run src/collect_conceptual.py select      # seeded screening toward TARGET

Open-access candidates are downloaded and screened on full text. Paywalled candidates are
screened on their abstract and, if they pass, listed in data/manual_retrieval_conceptual.csv
for manual retrieval; each takes a place in seeded order. Required for `select`:
OPENAI_API_KEY.
"""

from __future__ import annotations

import csv
import json
import os
import re
import sys
import time

import pymupdf

from atlas.common import (
    INVENTORY_DIR, RAW_DIR, ROOT, add_to_manifest, http_get, log_decision, normalize_url,
    now_iso, read_log, read_manifest, seeded_order, sha256_bytes,
)
from collect_openalex import API, MIN_PAGES, PEER_REVIEW, SOR, abstract_text, fetch_fulltext, pdf_urls

CORPUS = "scholarly_conceptual"
PREFIX = "SCC"
YEARS = "2016-2025"
TARGET = 50
SPARES = 10  # extra paywalled candidates listed in case retrieved PDFs fail screening
FILTERS = "type:article,language:en,primary_location.source.type:journal"
INVENTORY = INVENTORY_DIR / CORPUS / "openalex.json"
MANUAL_LIST = ROOT / "data" / "manual_retrieval_conceptual.csv"
MANUAL_DIR = ROOT / "data" / "manual" / "scholarly"
SELECT_FIELDS = "id,doi,title,publication_date,abstract_inverted_index,best_oa_location,locations"

# Chosen by the researchers before seeded selection (README 2.8): the Reading Research
# Quarterly science of reading special issue picks, Reinking et al. (2023), and
# Castles, Rastle & Nation (2018).
RESEARCHER = {
    "10.1002/rrq.343": "Cervetti",
    "10.1002/rrq.411": "Duke",
    "10.1002/rrq.352": "Informs21st",
    "10.1002/rrq.334": "Ehri",
    "10.1002/rrq.349": "What Constitutes",
    "10.1177/01614681231155688": "reinking",
    "10.1177/1529100618772271": "Reading Wars",
}


def _key():
    return {"api_key": os.environ["OPENALEX_API_KEY"]} if os.environ.get("OPENALEX_API_KEY") else {}


def build_inventory() -> None:
    records, seen = [], set()
    for peer in PEER_REVIEW:
        cursor = "*"
        while cursor:
            data = http_get(API, params={
                "filter": f"title_and_abstract.search:{SOR},publication_year:{YEARS},{FILTERS},{peer}",
                "per_page": 200, "cursor": cursor, "select": SELECT_FIELDS, **_key()}).json()
            for w in data["results"]:
                url = normalize_url(w.get("doi") or w["id"])
                if url in seen:
                    continue
                seen.add(url)
                records.append({"source_url": url, "openalex_id": w["id"],
                                "title": w.get("title") or "", "date": w.get("publication_date") or "",
                                "abstract": abstract_text(w.get("abstract_inverted_index")),
                                "pdf_urls": pdf_urls(w)})
            cursor = data["meta"].get("next_cursor") if data["results"] else None
            time.sleep(1)
    INVENTORY.parent.mkdir(parents=True, exist_ok=True)
    INVENTORY.write_text(json.dumps({
        "corpus": CORPUS, "query": SOR, "years": YEARS, "filters": FILTERS,
        "peer_review": " OR ".join(PEER_REVIEW), "search_date": now_iso(),
        "count": len(records), "records": records}, indent=1, ensure_ascii=False))
    print(f"{len(records)} records -> {INVENTORY.relative_to(ROOT)}")


def _next_id() -> int:
    ids = [int(r["doc_id"].split("-")[1]) for r in read_manifest() if r["doc_id"].startswith(PREFIX)]
    return max(ids, default=0) + 1


def _add(url: str, title: str, date: str, content: bytes, group: str) -> str:
    doc_id = f"{PREFIX}-{_next_id():03d}"
    dest = RAW_DIR / CORPUS / f"{doc_id}.pdf"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(content)
    add_to_manifest({"doc_id": doc_id, "title": title, "corpus": CORPUS, "date": date,
                     "source_url": url, "state": "", "search_group": group,
                     "file": str(dest.relative_to(ROOT)), "sha256": sha256_bytes(content)})
    return doc_id


def add_researcher() -> None:
    have = {r["source_url"] for r in read_manifest() if r["corpus"] == CORPUS}
    for doi, pattern in RESEARCHER.items():
        url = normalize_url(f"https://doi.org/{doi}")
        if url in have:
            continue
        path = next(p for p in MANUAL_DIR.glob("*.pdf") if re.search(re.escape(pattern), p.name, re.I))
        work = http_get(f"{API}/doi:{doi}", params={"select": "title,publication_date", **_key()}).json()
        time.sleep(1)
        title, date = work.get("title") or "", work.get("publication_date") or ""
        if not title or not date:  # OpenAlex has no record for some DOIs; use Crossref
            cr = http_get(f"https://api.crossref.org/works/{doi}").json()["message"]
            title = title or cr["title"][0]
            parts = (cr.get("published") or cr.get("issued"))["date-parts"][0]
            date = date or "-".join(f"{p:02d}" for p in parts)
        work["publication_date"] = date
        content = path.read_bytes()
        log_decision({"corpus": CORPUS, "stratum": YEARS, "rank": "", "source_url": url,
                      "title": title, "decision": "include", "criterion": "researcher selected",
                      "reason": "Selected by the researchers before seeded selection (README 2.8).",
                      "model": ""})
        doc_id = _add(url, title, work.get("publication_date") or "", content, "researcher")
        path.unlink()
        print(f"{doc_id}  {title[:80]}")


def select() -> None:
    from atlas.screen import screen  # needs OPENAI_API_KEY

    inv = json.loads(INVENTORY.read_text())["records"]
    logged = {r["source_url"] for r in read_log() if r["corpus"] == CORPUS}
    main = {r["source_url"] for r in read_manifest() if r["corpus"] != CORPUS}
    listed = list(csv.DictReader(MANUAL_LIST.open(encoding="utf-8"))) if MANUAL_LIST.exists() else []
    for rank, rec in enumerate(seeded_order(inv), start=1):
        included = sum(1 for r in read_manifest() if r["corpus"] == CORPUS)
        needed = sum(1 for r in listed if r["role"] == "needed")
        if included >= TARGET or (included + needed >= TARGET and len(listed) - needed >= SPARES):
            break
        url = rec["source_url"]
        if url in logged or url in main:
            continue
        base = {"corpus": CORPUS, "stratum": YEARS, "rank": rank, "source_url": url,
                "title": rec["title"]}
        print(f"#{rank:<4d} {rec['title'][:70]}", flush=True)
        fetched = fetch_fulltext(rec)
        if fetched is not None:
            text, content = fetched
            with pymupdf.open(stream=content, filetype="pdf") as doc:
                pages = doc.page_count
            if pages < MIN_PAGES:
                log_decision({**base, "decision": "exclude", "criterion": "length", "model": "",
                              "reason": f"Article PDF has {pages} pages (minimum {MIN_PAGES})."})
                print(f"       exclude: {pages} pages", flush=True)
                continue
            result = screen(CORPUS, rec["title"], text)
            log_decision({**base, "decision": "include" if result["eligible"] else "exclude",
                          "criterion": result["criterion"], "reason": result["reason"],
                          "model": result["model"]})
            if result["eligible"]:
                doc_id = _add(url, rec["title"], rec["date"], content, "science_of_reading")
                print(f"       INCLUDE {doc_id}", flush=True)
            else:
                print(f"       exclude: {result['criterion']}", flush=True)
            continue
        # Paywalled: screen the abstract; passing candidates go to the manual retrieval list.
        if not rec["abstract"]:
            log_decision({**base, "decision": "exclude", "criterion": "accessible full text",
                          "reason": "No retrievable PDF and no abstract to prescreen.", "model": ""})
            print("       exclude: no PDF, no abstract", flush=True)
            continue
        result = screen(CORPUS, rec["title"], "ABSTRACT ONLY:\n" + rec["abstract"])
        log_decision({**base, "decision": "list" if result["eligible"] else "exclude",
                      "criterion": "abstract passed; listed for manual retrieval" if result["eligible"]
                      else result["criterion"], "reason": result["reason"], "model": result["model"]})
        if not result["eligible"]:
            print(f"       exclude (abstract): {result['criterion']}", flush=True)
            continue
        role = "needed" if included + needed < TARGET else "spare"
        listed.append({"order": len(listed) + 1, "role": role, "seed_rank": rank,
                       "year": rec["date"][:4], "title": rec["title"], "link": url,
                       "save_as": re.sub(r"[^A-Za-z0-9]+", "_", url.split("doi.org/")[-1]).strip("_") + ".pdf"})
        _write_list(listed)
        print(f"       LIST for retrieval ({role})", flush=True)
    included = sum(1 for r in read_manifest() if r["corpus"] == CORPUS)
    needed = sum(1 for r in listed if r["role"] == "needed")
    print(f"\n{included} included, {needed} listed as needed, {len(listed) - needed} spares "
          f"-> {included + needed}/{TARGET}")


def _write_list(rows: list[dict]) -> None:
    with MANUAL_LIST.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["order", "role", "seed_rank", "year", "title", "link", "save_as"])
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    {"inventory": build_inventory, "researcher": add_researcher, "select": select}.get(
        cmd, lambda: print(__doc__))()
