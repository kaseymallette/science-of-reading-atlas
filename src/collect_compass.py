"""State educational agency corpus: inventory from The Reading League Compass.

Usage:
    uv run src/collect_compass.py inventory   # read each state's Compass page (~9 min)

The Compass robots.txt sets Crawl-delay: 10, so every request waits 10 s.
Each state's inventory is every link on its Compass state page, with the link text
and the questionnaire item it answers. Washington, D.C. is excluded (README 2.1).
"""

from __future__ import annotations

import json
import re
import sys
import time
from urllib.parse import parse_qs, unquote, urlparse

import trafilatura

from atlas.common import INVENTORY_DIR, http_get, normalize_url, now_iso

SITEMAP = "https://compass.thereadingleague.org/trl_state-sitemap.xml"
CRAWL_DELAY = 10
EXCLUDED = {"washington-dc"}
INVENTORY = INVENTORY_DIR / "agencies" / "compass.json"
LINK = re.compile(r"\[([^\]]*)\]\((https?://[^)\s]+)\)")


def polite_get(url: str):
    time.sleep(CRAWL_DELAY)
    return http_get(url)


def unwrap(url: str) -> str:
    """Undo Outlook safelinks wrappers."""
    if "safelinks.protection.outlook.com" in url:
        target = parse_qs(urlparse(url).query).get("url")
        if target:
            return unquote(target[0])
    return url


def state_links(html: str) -> tuple[str, list[dict]]:
    text = trafilatura.extract(html, include_links=True) or ""
    updated = next((m.group(0) for m in re.finditer(r"Updated \d{4}", text)), "")
    links, seen, question = [], set(), ""
    for line in text.splitlines():
        plain = LINK.sub(r"\1", line).strip()
        if plain.endswith("?"):
            question = plain
            continue
        for anchor, raw in LINK.findall(line):
            url = normalize_url(unwrap(raw))
            if url in seen or "compass.thereadingleague.org" in url:
                continue
            seen.add(url)
            links.append({"source_url": url, "anchor": anchor.strip(), "question": question,
                          "host": urlparse(url).netloc,
                          "pdf": ".pdf" in url.lower()})
    return updated, links


def build_inventory() -> None:
    sitemap = http_get(SITEMAP).text
    pages = sorted(re.findall(r"<loc>([^<]+)</loc>", sitemap))
    states = {}
    for url in pages:
        slug = url.rstrip("/").split("/")[-1]
        if slug in EXCLUDED:
            continue
        resp = polite_get(url)
        if resp.status_code != 200:
            print(f"{slug:16s} HTTP {resp.status_code}", flush=True)
            states[slug] = {"page": url, "status": resp.status_code, "links": []}
            continue
        updated, links = state_links(resp.text)
        states[slug] = {"page": url, "status": 200, "updated": updated, "links": links}
        pdfs = sum(link["pdf"] for link in links)
        print(f"{slug:16s} {len(links):3d} links  {pdfs:3d} PDF  {updated}", flush=True)
    INVENTORY.parent.mkdir(parents=True, exist_ok=True)
    INVENTORY.write_text(json.dumps({"searched_at": now_iso(), "sitemap": SITEMAP,
                                     "states": states}, indent=1))
    total = sum(len(s["links"]) for s in states.values())
    print(f"\n{len(states)} states, {total} links -> {INVENTORY}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "inventory":
        build_inventory()
    else:
        print(__doc__)
