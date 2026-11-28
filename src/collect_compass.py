"""State educational agency corpus: inventory from The Reading League Compass.

Usage:
    uv run src/collect_compass.py inventory   # read each state's Compass page (~9 min)
    uv run src/collect_compass.py ingest-saved   # add pages saved from a browser to data/manual/agencies/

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


MANUAL_DIR = INVENTORY_DIR.parent / "manual" / "agencies"


def ingest_saved() -> None:
    """Add state pages saved from a browser (any .html in data/manual/agencies/).
    The state is read from the page's canonical URL, so file names do not matter."""
    data = json.loads(INVENTORY.read_text())
    for path in sorted(MANUAL_DIR.glob("*.htm*")):
        html = path.read_text(encoding="utf-8", errors="replace")
        m = re.search(r'policymakers-and-state-education-agencies/([a-z-]+)/', html)
        if not m or m.group(1) in EXCLUDED:
            print(f"{path.name}: not a Compass state page, skipped")
            continue
        slug = m.group(1)
        updated, links = state_links(html)
        data["states"][slug] = {"page": f"https://compass.thereadingleague.org/paths/"
                                f"policymakers-and-state-education-agencies/{slug}/",
                                "status": 200, "updated": updated, "links": links,
                                "saved_manually": path.name}
        print(f"{slug:16s} {len(links):3d} links  {sum(l['pdf'] for l in links):3d} PDF  "
              f"{updated}  (from {path.name})")
    INVENTORY.write_text(json.dumps(data, indent=1))
    empty = [s for s, v in data["states"].items() if not v["links"]]
    print(f"\nStates still without links: {', '.join(empty) or 'none'}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "inventory":
        build_inventory()
    elif cmd == "ingest-saved":
        ingest_saved()
    else:
        print(__doc__)
