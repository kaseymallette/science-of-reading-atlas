"""Second popular press corpus: nonprofit education newsrooms (Chalkbeat, The Hechinger
Report, The 74), pooled. Same design as Education Week (README 2.4-2.5): 2016-2025
with no year quota, headline-slug tiers, reported news only.

Usage:
    uv run src/collect_newsrooms.py urls chalkbeat   # list every article URL and date (resumable);
                                                     # likewise: urls hechinger, urls the74
    uv run src/collect_newsrooms.py inventory   # filter by year and tier; print counts
    uv run src/collect_newsrooms.py select      # 50 across 2016-2025, seeded, tier by tier

All three sites allow general crawlers in robots.txt and set no crawl delay; requests
are spaced 2 s apart (Chalkbeat) or 5 s apart (WordPress sites), and after HTTP 429 the script waits before retrying. Article lists come from Chalkbeat's section sitemaps (dates are in
the URL) and from the WordPress REST API of The Hechinger Report and The 74.
"""

from __future__ import annotations

import json
import re
import sys
import time
from collections import Counter
from urllib.parse import urlparse

from atlas.common import INVENTORY_DIR, http_get, normalize_url, now_iso
from collect_edweek import TIERS, tier_of

CORPUS = "press_nonprofit"
YEARS = [str(y) for y in range(2016, 2026)]
DELAYS = {"chalkbeat": 2, "hechinger": 5, "the74": 5}  # seconds between requests
BACKOFF = 120  # seconds to wait after HTTP 429 (Too Many Requests)
DIR = INVENTORY_DIR / CORPUS
INVENTORY = DIR / "inventory.json"
CHALKBEAT_INDEX = "https://www.chalkbeat.org/arc/outboundfeeds/sitemap-section-index/?outputType=xml"
WP_SITES = {
    "hechinger": ("https://hechingerreport.org/wp-json/wp/v2/", ["posts"]),
    "the74": ("https://www.the74million.org/wp-json/wp/v2/", ["article", "zero2eight"]),
}
_last = 0.0
DELAY = 5


def get(url: str, **kw):
    global _last
    wait = DELAY - (time.monotonic() - _last)
    if wait > 0:
        time.sleep(wait)
    for attempt in range(6):
        try:
            resp = http_get(url, timeout=(10, 60), retries=1, **kw)
        finally:
            _last = time.monotonic()
        if resp.status_code != 429:
            return resp
        pause = int(resp.headers.get("Retry-After", "0") or 0) or BACKOFF * (attempt + 1)
        print(f"  429 from {urlparse(url).netloc}; waiting {pause} s", flush=True)
        time.sleep(pause)
    resp.raise_for_status()
    return resp


def _cache_path(outlet: str):
    return DIR / f"urls_{outlet}.json"


def _load(outlet: str) -> dict:
    path = _cache_path(outlet)
    cache = json.loads(path.read_text()) if path.exists() else {"done": [], "articles": {}}
    cache["outlet"] = outlet
    return cache


def _save(cache: dict) -> None:
    DIR.mkdir(parents=True, exist_ok=True)
    _cache_path(cache["outlet"]).write_text(json.dumps(cache, indent=0))


def chalkbeat(cache: dict) -> None:
    sections = re.findall(r"<loc>([^<]+)</loc>", get(CHALKBEAT_INDEX).text)
    for section in sections:
        if section in cache["done"]:
            continue
        offset, n = 0, 0
        while True:
            xml = get(section.replace("&amp;", "&") + (f"&from={offset}" if offset else "")).text
            urls = re.findall(r"<loc>([^<]+)</loc>", xml)
            for u in urls:
                m = re.search(r"chalkbeat\.org/(?:[a-z-]+/)?(\d{4})/(\d{1,2})/(\d{1,2})/([^/?#]+)", u)
                if m:
                    y, mo, d, slug = m.groups()
                    cache["articles"][normalize_url(u)] = {
                        "outlet": "chalkbeat", "date": f"{y}-{int(mo):02d}-{int(d):02d}",
                        "slug": slug, "title": ""}
                    n += 1
            if len(urls) < 100:
                break
            offset += 100
        cache["done"].append(section)
        _save(cache)
        print(f"chalkbeat {section.split('/category/')[-1][:50]:50s} {n}", flush=True)


def wordpress(cache: dict, outlet: str) -> None:
    base, types = WP_SITES[outlet]
    for ptype in types:
        key = f"{outlet}:{ptype}"
        if key in cache["done"]:
            continue
        page = cache.get("pages", {}).get(key, 0) + 1
        while True:
            resp = get(base + ptype, params={
                "per_page": 100, "page": page, "after": "2016-01-01T00:00:00",
                "before": "2026-01-01T00:00:00", "_fields": "date,link,slug,title"})
            if resp.status_code == 400:  # past the last page
                break
            resp.raise_for_status()
            posts = resp.json()
            for p in posts:
                cache["articles"][normalize_url(p["link"])] = {
                    "outlet": outlet, "date": p["date"][:10], "slug": p["slug"],
                    "title": re.sub(r"<[^>]+>", "", (p.get("title") or {}).get("rendered", ""))}
            cache.setdefault("pages", {})[key] = page
            _save(cache)
            if page >= int(resp.headers.get("X-WP-TotalPages", page)):
                break
            page += 1
        cache["done"].append(key)
        _save(cache)
        print(f"{key}: {sum(1 for a in cache['articles'].values() if a['outlet'] == outlet)}", flush=True)


def collect_urls(outlet: str) -> None:
    """One outlet per process, so the three sites can be listed at the same time."""
    global DELAY
    DELAY = DELAYS[outlet]
    cache = _load(outlet)
    chalkbeat(cache) if outlet == "chalkbeat" else wordpress(cache, outlet)
    print(f"{outlet}: {len(cache['articles'])} articles", flush=True)


def build_inventory() -> None:
    articles = {}
    for outlet in DELAYS:
        articles.update(_load(outlet)["articles"])
    records = []
    for url, a in articles.items():
        year = a["date"][:4]
        if year not in YEARS:
            continue
        found = tier_of(a["slug"])
        if not found:
            continue
        tier, matched = found
        records.append({"source_url": url, "outlet": a["outlet"], "date": a["date"],
                        "year": year, "slug": a["slug"], "title": a["title"],
                        "tier": tier, "matched": matched, "month": a["date"][:7]})
    DIR.mkdir(parents=True, exist_ok=True)
    INVENTORY.write_text(json.dumps({
        "corpus": CORPUS, "years": YEARS, "tiers": dict(TIERS), "built_at": now_iso(),
        "count": len(records), "records": records}, indent=1, ensure_ascii=False))
    table = Counter((r["year"], r["tier"]) for r in records)
    outlets = Counter((r["year"], r["outlet"]) for r in records)
    print(f"{'year':6s} {'SoR':>5s} {'reading':>8s} {'subjects':>9s}   chalkbeat hechinger the74")
    for y in YEARS:
        print(f"{y:6s} {table[(y, 'science_of_reading')]:5d} {table[(y, 'reading')]:8d} "
              f"{table[(y, 'subjects')]:9d}   {outlets[(y, 'chalkbeat')]:9d} "
              f"{outlets[(y, 'hechinger')]:9d} {outlets[(y, 'the74')]:5d}")
    print(f"{len(records)} candidates -> {INVENTORY}")


TARGET = 50
SELECT_TIERS = ["science_of_reading", "reading"]  # subjects only with the researchers' approval
MIN_TEXT_CHARS = 2000
PREFIX = "PNP"


def opinion_url(rec: dict) -> str | None:
    url, slug = rec["source_url"], rec["slug"]
    if "/opinion" in url or slug.startswith(("opinion-", "commentary-")) or "/first-person/" in url:
        return "Opinion or first-person piece (marked in URL)."
    return None


def _opening(text: str) -> str:
    return re.sub(r"[^a-z]", "", text.lower())[:300]


def select() -> None:
    """50 articles across 2016-2025 with no year quota: all science of reading candidates
    in seeded order, then all reading candidates in seeded order."""
    import trafilatura
    from atlas.common import (RAW_DIR, ROOT, add_to_manifest, log_decision, read_log,
                              read_manifest, seeded_order, sha256_bytes)
    from atlas.screen import screen  # needs OPENAI_API_KEY

    global DELAY
    inv = json.loads(INVENTORY.read_text())["records"]
    logged = {r["source_url"] for r in read_log() if r["corpus"] == CORPUS}
    openings = {}
    for r in read_manifest():
        if r["corpus"] == CORPUS and (ROOT / r["file"]).exists():
            t = trafilatura.extract((ROOT / r["file"]).read_bytes().decode("utf-8", "replace")) or ""
            openings[_opening(t)] = r["doc_id"]
    for tier in SELECT_TIERS:
        for rank, rec in enumerate(seeded_order([r for r in inv if r["tier"] == tier]), start=1):
            have = sum(1 for r in read_manifest() if r["corpus"] == CORPUS)
            if have >= TARGET:
                print(f"\nDone: {have}/{TARGET}")
                return
            url = rec["source_url"]
            if url in logged:
                continue
            base = {"corpus": CORPUS, "stratum": "2016-2025", "rank": f"{tier}:{rank}",
                    "source_url": url, "title": rec["title"] or rec["slug"].replace("-", " ")}
            if reason := opinion_url(rec):
                log_decision({**base, "decision": "exclude", "criterion": "document type",
                              "reason": reason, "model": ""})
                continue
            print(f"[{tier}] #{rank:<4d} {rec['outlet']:9s} {rec['date']} {rec['slug'][:60]}", flush=True)
            DELAY = DELAYS[rec["outlet"]]
            resp = get(url)
            html = resp.content if resp.status_code == 200 else b""
            page = html.decode("utf-8", "replace") if html else ""
            text = trafilatura.extract(page) if page else None
            if not text or len(text.strip()) < MIN_TEXT_CHARS:
                log_decision({**base, "decision": "exclude", "criterion": "accessible full text",
                              "reason": "Full text not retrievable.", "model": ""})
                print("       exclude: no full text", flush=True)
                continue
            meta = trafilatura.extract_metadata(page)
            title = meta.title if meta and meta.title else base["title"]
            base["title"] = title
            if (op := _opening(text)) in openings:
                log_decision({**base, "decision": "exclude", "criterion": "duplicate",
                              "reason": f"Same story as {openings[op]}.", "model": ""})
                print(f"       exclude: same story as {openings[op]}", flush=True)
                continue
            result = screen("press", title, text)
            log_decision({**base, "decision": "include" if result["eligible"] else "exclude",
                          "criterion": result["criterion"], "reason": result["reason"],
                          "model": result["model"]})
            if not result["eligible"]:
                print(f"       exclude: {result['criterion']}", flush=True)
                continue
            ids = [int(r["doc_id"].split("-")[1]) for r in read_manifest() if r["corpus"] == CORPUS]
            doc_id = f"{PREFIX}-{max(ids, default=0) + 1:03d}"
            dest = RAW_DIR / CORPUS / f"{doc_id}.html"
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(html)
            add_to_manifest({"doc_id": doc_id, "title": title, "corpus": CORPUS,
                             "date": rec["date"], "source_url": url, "state": "",
                             "search_group": tier, "file": str(dest.relative_to(ROOT)),
                             "sha256": sha256_bytes(html)})
            openings[op] = doc_id
            print(f"       INCLUDE {doc_id} ({rec['outlet']}, {rec['date'][:4]})", flush=True)
    have = sum(1 for r in read_manifest() if r["corpus"] == CORPUS)
    print(f"\nSTOPPED: science of reading and reading candidates used up at {have}/{TARGET}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "urls" and len(sys.argv) > 2 and sys.argv[2] in DELAYS:
        collect_urls(sys.argv[2])
    elif cmd == "inventory":
        build_inventory()
    elif cmd == "select":
        select()
    else:
        print(__doc__)
