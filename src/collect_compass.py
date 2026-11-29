"""State educational agency corpus: inventory from The Reading League Compass.

Usage:
    uv run src/collect_compass.py inventory   # read each state's Compass page (~9 min)
    uv run src/collect_compass.py ingest-saved   # add pages saved from a browser to data/manual/agencies/
    uv run src/collect_compass.py select [state]  # screen each state's links in seeded order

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


CORPUS = "agency"
PREFIX = "AGY"
FETCH_DELAY = 2  # state agency sites; spread across many hosts
MIN_TEXT_CHARS = 1000


ARCHIVE = "https://web.archive.org/web/2026id_/"  # closest 2026 snapshot, original bytes


def _fetch(url: str, archive: bool = False) -> tuple[str, bytes, str] | None:
    """Return (text, original bytes, extension) for a PDF or HTML document, or None.
    With archive=True the document is read from its Internet Archive snapshot (Texas:
    tea.texas.gov refuses requests)."""
    import pymupdf
    time.sleep(FETCH_DELAY)
    try:
        resp = http_get(ARCHIVE + url if archive else url, timeout=(10, 60), retries=2)
    except Exception:
        return None
    if resp.status_code != 200 or not resp.content:
        return None
    if resp.content.startswith(b"%PDF"):
        try:
            with pymupdf.open(stream=resp.content, filetype="pdf") as doc:
                text = "\n".join(page.get_text() for page in doc)
        except Exception:
            return None
        ext = "pdf"
    elif "html" in resp.headers.get("Content-Type", ""):
        text = trafilatura.extract(resp.text) or ""
        ext = "html"
    else:
        return None
    return (text, resp.content, ext) if len(text.strip()) >= MIN_TEXT_CHARS else None


def select(only_state: str | None = None) -> None:
    """For each state, screen its Compass links in seeded order; keep the first eligible."""
    from atlas.common import RAW_DIR, ROOT, add_to_manifest, log_decision, read_log, read_manifest, \
        seeded_order, sha256_bytes
    from atlas.screen import screen  # needs OPENAI_API_KEY

    states = json.loads(INVENTORY.read_text())["states"]
    logged = {(r["stratum"], r["source_url"]) for r in read_log() if r["corpus"] == CORPUS}
    for slug in sorted(states):
        if only_state and slug != only_state:
            continue
        name = slug.replace("-", " ").title()
        if any(r["corpus"] == CORPUS and r["state"] == name for r in read_manifest()):
            continue
        links = seeded_order(states[slug]["links"])
        print(f"== {name}: {len(links)} links", flush=True)
        chosen = None
        for rank, link in enumerate(links, start=1):
            url = link["source_url"]
            if (name, url) in logged:
                continue
            base = {"corpus": CORPUS, "stratum": name, "rank": rank, "source_url": url,
                    "title": link["anchor"]}
            got = _fetch(url, archive=link.get("archive", False))
            if got is None:
                log_decision({**base, "decision": "exclude", "criterion": "accessible full text",
                              "reason": "No retrievable PDF or HTML document with extractable text.",
                              "model": ""})
                print(f"   #{rank:<3d} no text   {url[:80]}", flush=True)
                continue
            text, content, ext = got
            via = (link["question"] if not link["question"].endswith("?")
                   else f"Linked from The Reading League Compass, answering: {link['question']}")
            header = (f"State: {name}\nSource host: {link['host']}\n{via}\n"
                      f"Link text: {link['anchor']}\n\n")
            result = screen(CORPUS, link["anchor"] or url, header + text)
            log_decision({**base, "decision": "include" if result["eligible"] else "exclude",
                          "criterion": result["criterion"], "reason": result["reason"],
                          "model": result["model"]})
            if not result["eligible"]:
                print(f"   #{rank:<3d} exclude  {result['criterion'][:40]:40s} {url[:60]}", flush=True)
                continue
            chosen = (link, content, ext)
            break
        if chosen is None:
            print(f"   NONE ELIGIBLE for {name}", flush=True)
            continue
        link, content, ext = chosen
        ids = [int(r["doc_id"].split("-")[1]) for r in read_manifest() if r["corpus"] == CORPUS]
        doc_id = f"{PREFIX}-{max(ids, default=0) + 1:03d}"
        dest = RAW_DIR / "agencies" / f"{doc_id}.{ext}"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)
        add_to_manifest({"doc_id": doc_id, "title": link["anchor"], "corpus": CORPUS, "date": "",
                         "source_url": link["source_url"], "state": name,
                         "search_group": "compass", "file": str(dest.relative_to(ROOT)),
                         "sha256": sha256_bytes(content)})
        print(f"   INCLUDE {doc_id}  {link['anchor'][:60]}  {link['source_url'][:70]}", flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "inventory":
        build_inventory()
    elif cmd == "ingest-saved":
        ingest_saved()
    elif cmd == "select":
        select(sys.argv[2] if len(sys.argv) > 2 else None)
    else:
        print(__doc__)
