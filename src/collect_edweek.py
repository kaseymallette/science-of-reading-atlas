"""Popular press corpus: Education Week inventory from the public sitemap, and
seeded selection.

Usage:
    uv run src/collect_edweek.py sitemaps    # download all monthly sitemaps once (~50 min, resumable)
    uv run src/collect_edweek.py inventory   # filter saved sitemap URLs by tier (instant)
    uv run src/collect_edweek.py select      # 5 per year, 2016-2025, tier by tier
    uv run src/collect_edweek.py select 2016 reading   # one year, one tier only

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
# README 2.4-2.5: the last 10 full years, 5 articles per year. Within each year, headlines
# are screened tier by tier: "science of reading" headlines first, then "reading", "early
# literacy", or teacher education headlines, then headlines matching the ten subject areas. Each headline belongs to the first tier it
# matches (whole words in the headline slug of the article URL).
YEARS = [str(y) for y in range(2016, 2026)]
PER_YEAR = 5
MIN_TEXT_CHARS = 2000
CRAWL_DELAY = 10
SITEMAP_INDEX = "https://www.edweek.org/sitemap.xml"
NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
TIERS = [
    ("science_of_reading", ["science of reading"]),
    ("reading", ["reading", "early literacy", "teacher preparation", "teacher prep",
                 "teacher education", "teacher knowledge", "professional development"]),
    # The ten subject areas: the scholarly search phrases plus single-word forms.
    # Phrases that contain "reading" also match the first tier, which takes precedence.
    ("subjects", ["phonemic awareness", "phonics", "fluency", "reading fluency", "vocabulary",
                  "vocabulary instruction", "comprehension", "reading comprehension",
                  "oral language", "motivation", "reading motivation", "engagement",
                  "reading engagement", "english learners", "english language learners",
                  "dual language learners", "bilingual", "assessment", "reading assessment",
                  "screening", "reading screening", "progress monitoring", "writing",
                  "writing instruction", "spelling instruction", "spelling"]),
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


def tier_of(slug: str) -> tuple[str, list[str]] | None:
    padded = f"-{slug}-"
    for name, phrases in TIERS:
        matched = [p for p in phrases if f"-{p.replace(' ', '-')}-" in padded]  # whole words
        if matched:
            return name, matched
    return None


def build_inventory() -> None:
    cache = json.loads(SITEMAP_CACHE.read_text())
    records, seen = [], set()
    for urls in cache["months"].values():
        for url in urls:
            m = re.search(r"/(\d{4})/(\d{2})/?$", url)
            if not m or m[1] not in YEARS:
                continue
            slug = slug_of(url)
            hit = tier_of(slug)
            url_n = normalize_url(url)
            if not hit or url_n in seen:
                continue
            seen.add(url_n)
            records.append({"source_url": url_n, "slug": slug, "month": f"{m[1]}-{m[2]}",
                            "year": m[1], "tier": hit[0], "matched": hit[1]})
    INVENTORY.parent.mkdir(parents=True, exist_ok=True)
    INVENTORY.write_text(json.dumps({
        "corpus": CORPUS, "source": SITEMAP_INDEX, "years": YEARS,
        "tiers": dict(TIERS),
        "match": "phrase as whole words in the headline slug; first matching tier",
        "search_date": cache.get("fetched", now_iso()), "count": len(records), "records": records,
    }, indent=1))
    print(f"{len(records)} articles in inventory")
    print("year  " + "  ".join(f"{n:>8s}" for n, _ in TIERS))
    for y in YEARS:
        row = [sum(1 for r in records if r["year"] == y and r["tier"] == n
                   and not metadata_exclusion(r)) for n, _ in TIERS]
        print(f"{y}  " + "  ".join(f"{c:8d}" for c in row))


def metadata_exclusion(rec: dict) -> str | None:
    slug = rec["slug"]
    if slug.startswith("opinion-"):
        return "Opinion piece (marked in URL)."
    if slug.startswith("video-"):
        return "Video, not an article (marked in URL)."
    if "/sponsor" in rec["source_url"]:
        return "Sponsored content (marked in URL)."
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
        for name, _ in TIERS:
            if only_tier and name != only_tier:
                continue
            ordered += seeded_order([r for r in inv["records"]
                                     if r["year"] == year and r["tier"] == name])
        print(f"== {year}: {len(ordered)} candidates, {have} already selected", flush=True)
        for rank, rec in enumerate(ordered, start=1):
            if have >= PER_YEAR:
                break
            if rec["source_url"] in logged:
                continue
            got = screen_candidate(screen, rec, rank, year, next_id)
            if got:
                manifest.append(got)
                next_id += 1
                have += 1
                print(f"{year} {have}/{PER_YEAR}  {got['doc_id']}  [{rec['tier']}]  "
                      f"{got['title'][:60]}", flush=True)
        if have < PER_YEAR and only_tier:
            print(f"{year} {only_tier} tier done: {have}/{PER_YEAR}", flush=True)
        elif have < PER_YEAR:
            print(f"{year} SHORTFALL: {have}/{PER_YEAR} after exhausting inventory", flush=True)


def _opening(text: str) -> str:
    """First 300 letters of the story body, ignoring any repost line."""
    text = re.sub(r"^\s*Originally posted at[^.]*\.\s*", "", text)
    return re.sub(r"[^a-z]", "", text.lower())[:300]


def duplicate_exclusion(title: str, text: str) -> str | None:
    """Free checks for reposts, roundup briefs, and stories already selected."""
    if re.match(r"\s*Originally posted at", text):
        return "Repost of a story published elsewhere on Education Week."
    if title.lower().startswith("research report"):
        return "Roundup brief of several short research items."
    opening = _opening(text)
    for row in read_manifest():
        if row["corpus"] != CORPUS:
            continue
        path = ROOT / row["file"]
        if not path.exists():
            continue
        other = trafilatura.extract(path.read_bytes().decode("utf-8", "replace")) or ""
        if _opening(other) == opening:
            return f"Same story as {row['doc_id']}."
    return None


def screen_candidate(screen, rec: dict, rank: int, year: str, next_id: int) -> dict | None:
    """Check, fetch, and screen one candidate; return its manifest row if selected."""
    url = rec["source_url"]
    base = {"corpus": CORPUS, "stratum": year, "rank": rank, "source_url": url,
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
    date = rec["month"]  # publication month from the article URL
    base["title"] = title
    if reason := duplicate_exclusion(title, text):
        log_decision({**base, "decision": "exclude", "criterion": "duplicate",
                      "reason": reason, "model": ""})
        print(f"       exclude: {reason}", flush=True)
        return None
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
           "source_url": url, "state": "", "search_group": rec["tier"],
           "file": str(dest.relative_to(ROOT)), "sha256": sha256_bytes(html)}
    add_to_manifest(row)
    return row


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "sitemaps":
        fetch_sitemaps()
    elif cmd == "inventory":
        build_inventory()
    elif cmd == "select":  # optional: select <year> <tier>, e.g. select 2016 reading
        select(*(sys.argv[2:4]))
    else:
        sys.exit(__doc__)
