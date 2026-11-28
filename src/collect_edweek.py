"""Popular press corpus: Education Week inventory from the public sitemap, and
seeded selection.

Usage:
    uv run src/collect_edweek.py sitemaps    # download all monthly sitemaps once (~50 min, resumable)
    uv run src/collect_edweek.py inventory   # filter saved sitemap URLs by phrase (instant)
    uv run src/collect_edweek.py select      # screen in seeded order until 50 articles

EdWeek's robots.txt disallows automated use of /search and sets Crawl-delay: 10,
so the inventory is built from the public sitemap and every request waits 10 s.
Required for `select`: OPENAI_API_KEY.
"""

from __future__ import annotations

import json
import re
import sys
import time
import xml.etree.ElementTree as ET

import trafilatura

from atlas.common import (
    INVENTORY_DIR, RAW_DIR, ROOT, add_to_manifest, http_get, log_decision, normalize_url,
    now_iso, read_log, read_manifest, seeded_order, sha256_bytes,
)

CORPUS = "press"
# Sampled evenly across time: 10 articles from each period (README 2.5). Period
# boundaries are whole years chosen so each period holds roughly a fifth of the inventory.
PERIODS = [
    ("2000-2009", "2000-01", "2009-12"),
    ("2010-2014", "2010-01", "2014-12"),
    ("2015-2018", "2015-01", "2018-12"),
    ("2019-2023", "2019-01", "2023-12"),
    ("2024-2026", "2024-01", "2026-12"),
]
PER_PERIOD = 10
MIN_TEXT_CHARS = 2000
CRAWL_DELAY = 10
SITEMAP_INDEX = "https://www.edweek.org/sitemap.xml"
NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
# README 2.4 search phrases, matched against the headline slug in each article URL.
PHRASES = [
    "reading instruction", "early literacy", "science of reading",
    # National Reading Panel components
    "phonemic awareness", "phonics", "reading fluency", "vocabulary", "reading comprehension",
    # Extended subject areas (same phrases as the scholarly search groups)
    "oral language", "reading motivation", "reading engagement",
    "english learners", "english language learners", "dual language learners", "bilingual",
    "reading assessment", "reading screening", "progress monitoring",
    "writing instruction", "spelling instruction", "spelling",
]
INVENTORY = INVENTORY_DIR / CORPUS / "edweek.json"

_last_request = 0.0


def polite_get(url: str):
    """GET that honors EdWeek's Crawl-delay."""
    global _last_request
    wait = CRAWL_DELAY - (time.monotonic() - _last_request)
    if wait > 0:
        time.sleep(wait)
    try:
        return http_get(url, timeout=(10, 30), retries=2)
    finally:
        _last_request = time.monotonic()


def locs(xml_text: str) -> list[str]:
    root = ET.fromstring(xml_text)
    return [el.text.strip() for el in root.iterfind(".//sm:loc", NS) if el.text]


def slug_of(url: str) -> str:
    parts = [p for p in url.split("/") if p]
    # .../<section>/<slug>/<yyyy>/<mm>
    return parts[-3] if len(parts) >= 5 and re.fullmatch(r"\d{4}", parts[-2]) else parts[-1]


SITEMAP_CACHE = INVENTORY_DIR / CORPUS / "edweek_sitemap_urls.json"


def fetch_sitemaps() -> None:
    """Download every monthly sitemap once and save all article URLs (resumable)."""
    cache = json.loads(SITEMAP_CACHE.read_text()) if SITEMAP_CACHE.exists() else {"months": {}}
    months = locs(polite_get(SITEMAP_INDEX).text)
    print(f"{len(months)} monthly sitemaps, {len(cache['months'])} already saved", flush=True)
    SITEMAP_CACHE.parent.mkdir(parents=True, exist_ok=True)
    for i, month in enumerate(months, start=1):
        if month in cache["months"]:
            continue
        resp = polite_get(month)
        if resp.status_code != 200:
            print(f"  {month}: HTTP {resp.status_code}", flush=True)
            continue
        cache["months"][month] = locs(resp.text)
        cache["fetched"] = now_iso()
        SITEMAP_CACHE.write_text(json.dumps(cache, indent=0))
        if i % 25 == 0:
            n = sum(len(v) for v in cache["months"].values())
            print(f"  {i}/{len(months)} sitemaps, {n} article URLs", flush=True)
    n = sum(len(v) for v in cache["months"].values())
    print(f"done: {len(cache['months'])} sitemaps, {n} article URLs", flush=True)


def build_inventory() -> None:
    cache = json.loads(SITEMAP_CACHE.read_text())
    patterns = {p: p.replace(" ", "-") for p in PHRASES}
    records = []
    for urls in cache["months"].values():
        for url in urls:
            slug = slug_of(url)
            matched = [p for p, s in patterns.items() if f"-{s}-" in f"-{slug}-"]  # whole words
            if matched:
                m = re.search(r"/(\d{4})/(\d{2})/?$", url)
                records.append({
                    "source_url": normalize_url(url),
                    "slug": slug,
                    "month": f"{m[1]}-{m[2]}" if m else "",
                    "matched": matched,
                })
    seen, unique = set(), []
    for r in records:
        if r["source_url"] not in seen:
            seen.add(r["source_url"])
            unique.append(r)
    INVENTORY.parent.mkdir(parents=True, exist_ok=True)
    INVENTORY.write_text(json.dumps({
        "corpus": CORPUS, "source": SITEMAP_INDEX, "phrases": PHRASES,
        "match": "phrase as whole words in the headline slug of the article URL",
        "search_date": cache.get("fetched", now_iso()), "count": len(unique), "records": unique,
    }, indent=1))
    print(f"{len(unique)} articles in inventory")


def metadata_exclusion(rec: dict) -> str | None:
    slug = rec["slug"]
    if slug.startswith("opinion-"):
        return "Opinion piece (marked in URL)."
    if slug.startswith("video-"):
        return "Video, not an article (marked in URL)."
    if "/sponsor" in rec["source_url"]:
        return "Sponsored content (marked in URL)."
    if rec["month"] and rec["month"] < "2000-01":
        return "Published before January 1, 2000."
    return None


def select() -> None:
    from atlas.screen import screen  # needs OPENAI_API_KEY

    inv = json.loads(INVENTORY.read_text())
    logged = {r["source_url"] for r in read_log() if r["corpus"] == CORPUS}
    manifest = [r for r in read_manifest() if r["corpus"] == CORPUS]
    next_id = max((int(r["doc_id"].split("-")[1]) for r in manifest), default=0) + 1
    for period, start, end in PERIODS:
        pool = [r for r in inv["records"] if start <= r["month"] <= end]
        have = sum(1 for r in manifest if r["search_group"] == period)
        print(f"== {period}: {len(pool)} candidates, {have} already selected", flush=True)
        for rank, rec in enumerate(seeded_order(pool), start=1):
            if have >= PER_PERIOD:
                break
            url = rec["source_url"]
            if url in logged:
                continue
            got = screen_candidate(screen, rec, rank, period, next_id)
            if got:
                manifest.append(got)
                next_id += 1
                have += 1
                print(f"{period} {have}/{PER_PERIOD}  {got['doc_id']}  {got['title'][:60]}",
                      flush=True)
        if have < PER_PERIOD:
            print(f"{period} SHORTFALL: {have}/{PER_PERIOD} after exhausting inventory", flush=True)


def screen_candidate(screen, rec: dict, rank: int, period: str, next_id: int) -> dict | None:
    """Check, fetch, and screen one candidate; return its manifest row if selected."""
    url = rec["source_url"]
    base = {"corpus": CORPUS, "stratum": period, "rank": rank, "source_url": url,
            "title": rec["slug"].replace("-", " ")}
    if reason := metadata_exclusion(rec):
        log_decision({**base, "decision": "exclude", "criterion": "document type",
                      "reason": reason, "model": ""})
        return None
    print(f"#{rank:<4d} {rec['slug'][:70]}", flush=True)
    try:
        resp = polite_get(url)
    except Exception:
        resp = None
    html = resp.content if resp is not None and resp.status_code == 200 else b""
    text = trafilatura.extract(html.decode("utf-8", "replace")) if html else None
    if not text or len(text.strip()) < MIN_TEXT_CHARS:
        log_decision({**base, "decision": "exclude", "criterion": "accessible full text",
                      "reason": "Full text not retrievable without authentication.", "model": ""})
        print("       exclude: no full text", flush=True)
        return None
    meta = trafilatura.extract_metadata(html.decode("utf-8", "replace"))
    title = (meta.title if meta and meta.title else base["title"])
    date = (meta.date if meta and meta.date else rec["month"])
    base["title"] = title
    result = screen(CORPUS, title, text)
    decision = "include" if result["eligible"] else "exclude"
    log_decision({**base, "decision": decision, "criterion": result["criterion"],
                  "reason": result["reason"], "model": result["model"]})
    if not result["eligible"]:
        print(f"       exclude: {result['criterion']}", flush=True)
        return None
    doc_id = f"PRS-{next_id:03d}"
    dest = RAW_DIR / CORPUS / f"{doc_id}.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(html)  # original downloaded bytes
    row = {"doc_id": doc_id, "title": title, "corpus": CORPUS, "date": date,
           "source_url": url, "state": "", "search_group": period,
           "file": str(dest.relative_to(ROOT)), "sha256": sha256_bytes(html)}
    add_to_manifest(row)
    return row


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "sitemaps":
        fetch_sitemaps()
    elif cmd == "inventory":
        build_inventory()
    elif cmd == "select":
        select()
    else:
        sys.exit(__doc__)
