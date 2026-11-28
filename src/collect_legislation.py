"""State legislation corpus: Shanker Institute inventory and most-recent selection.

Usage:
    uv run src/collect_legislation.py inventory   # download each state's enacted laws (~9 min)
    uv run src/collect_legislation.py select      # most recent eligible law per state

The Shanker Institute's Survey of State Reading Legislation is published on Tableau
Public. Its "State View" sheet lists each state's enacted reading laws with the year
enacted and a link to the bill text. Tableau Public's robots.txt sets Crawl-delay: 10.
"""

from __future__ import annotations

import csv
import io
import json
import re
import sys
import time

import pymupdf

from atlas.common import (
    INVENTORY_DIR, RAW_DIR, ROOT, add_to_manifest, http_get, log_decision, normalize_url,
    now_iso, read_log, read_manifest, seeded_order, sha256_bytes,
)

CORPUS = "legislation"
CRAWL_DELAY = 10
VIEW = "https://public.tableau.com/views/SurveyofStateReadingLegislation/StateView.csv"
INVENTORY = INVENTORY_DIR / CORPUS / "shanker.json"

STATES = [
    "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut",
    "Delaware", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa",
    "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan",
    "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire",
    "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio",
    "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota",
    "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington", "West Virginia",
    "Wisconsin", "Wyoming",
]


def drive_id(url: str) -> str:
    m = re.search(r"/d/([A-Za-z0-9_-]+)", url) or re.search(r"[?&]id=([A-Za-z0-9_-]+)", url)
    return m[1] if m else ""


def build_inventory() -> None:
    states = {}
    for i, state in enumerate(STATES):
        if i:
            time.sleep(CRAWL_DELAY)
        resp = http_get(VIEW, params={":showVizHome": "no", "State Selection": state})
        rows = list(csv.DictReader(io.StringIO(resp.content.decode("utf-8-sig"))))
        bills = []
        for r in rows:
            r = {k.strip(): (v or "").strip() for k, v in r.items()}
            bills.append({
                "bill": r.get("Bill", ""),
                "enacted_year": r.get("Enacted", ""),
                "flagship": r.get("Flagship Bill", "") not in ("", "✘"),
                "priority_areas": r.get("Discussed Priority Areas", ""),
                "text_url": r.get("URL", ""),
                "drive_id": drive_id(r.get("URL", "")),
            })
        states[state] = bills
        print(f"{state:16s} {len(bills):3d} enacted laws", flush=True)
    INVENTORY.parent.mkdir(parents=True, exist_ok=True)
    INVENTORY.write_text(json.dumps({
        "corpus": CORPUS, "source": "Albert Shanker Institute, Survey of State Reading Legislation",
        "url": VIEW, "search_date": now_iso(),
        "count": sum(len(b) for b in states.values()), "states": states,
    }, indent=1, ensure_ascii=False))
    print(f"{sum(len(b) for b in states.values())} laws across "
          f"{sum(1 for b in states.values() if b)} states")


MIN_TEXT_CHARS = 1000
HEAD_CHARS = 4000
EXCERPT_CHARS = 40000
CONTEXT_LINES = 6
READING = re.compile(r"read|literac|dyslexi|phonic|phonem|decod|vocabular|comprehension|fluen", re.I)


def screening_text(text: str) -> str:
    """Long bills: the opening of the bill plus every passage that mentions reading
    (matching lines with surrounding context), so reading sections deep inside large
    bills reach the screener. Capped at EXCERPT_CHARS."""
    if len(text) <= EXCERPT_CHARS:
        return text
    head = text[:HEAD_CHARS]
    lines = text[HEAD_CHARS:].splitlines()
    keep = set()
    for i, line in enumerate(lines):
        if READING.search(line):
            keep.update(range(max(0, i - CONTEXT_LINES), min(len(lines), i + CONTEXT_LINES + 1)))
    parts, prev = [], -2
    for i in sorted(keep):
        if i != prev + 1:
            parts.append("\n[...]\n")
        parts.append(lines[i])
        prev = i
    body = "\n".join(parts)
    note = ("[Excerpt: the bill opening, then every passage mentioning reading or literacy, "
            "from a bill of {:,} characters.]\n\n".format(len(text)))
    return (note + head + body)[:EXCERPT_CHARS]


def ordered(bills: list[dict]) -> list[dict]:
    """Most recent first by year enacted; ties within a year broken with seed 42
    (sorted by normalized URL, then shuffled with random.Random(42))."""
    by_year: dict[str, list[dict]] = {}
    for b in bills:
        by_year.setdefault(b["enacted_year"], []).append(b)
    out = []
    for year in sorted(by_year, reverse=True):
        out.extend(seeded_order(by_year[year]))
    return out


def fetch_bill_text(bill: dict) -> tuple[str, bytes] | None:
    if not bill["drive_id"]:
        return None
    try:
        resp = http_get("https://drive.google.com/uc",
                        params={"export": "download", "id": bill["drive_id"]},
                        timeout=(10, 120), retries=2)
    except Exception:
        return None
    if resp.status_code != 200 or not resp.content.startswith(b"%PDF"):
        return None
    try:
        with pymupdf.open(stream=resp.content, filetype="pdf") as doc:
            text = "\n".join(page.get_text() for page in doc)
    except Exception:
        return None
    return (text, resp.content) if len(text.strip()) >= MIN_TEXT_CHARS else None


def select() -> None:
    from atlas.screen import screen  # needs OPENAI_API_KEY

    inv = json.loads(INVENTORY.read_text())
    logged = {(r["stratum"], r["source_url"]) for r in read_log() if r["corpus"] == CORPUS}
    manifest = [r for r in read_manifest() if r["corpus"] == CORPUS]
    done_states = {r["state"] for r in manifest}
    next_id = max((int(r["doc_id"].split("-")[1]) for r in manifest), default=0) + 1
    missing = []
    for state in STATES:
        if state in done_states:
            continue
        bills = [{**b, "source_url": normalize_url(b["text_url"])} for b in inv["states"].get(state, [])
                 if b["text_url"]]
        chosen = None
        for rank, bill in enumerate(ordered(bills), start=1):
            url = bill["source_url"]
            if (state, url) in logged:
                continue
            title = f"{state} {bill['bill']} ({bill['enacted_year']})"
            base = {"corpus": CORPUS, "stratum": state, "rank": rank, "source_url": url,
                    "title": title, "model": ""}
            if not bill["enacted_year"].isdigit() or int(bill["enacted_year"]) < 2000:
                log_decision({**base, "decision": "exclude", "criterion": "temporal scope",
                              "reason": "Enactment year missing or before 2000."})
                continue
            print(f"{state:16s} #{rank:<3d} {bill['bill']} ({bill['enacted_year']})", flush=True)
            fetched = fetch_bill_text(bill)
            if fetched is None:
                log_decision({**base, "decision": "exclude", "criterion": "accessible full text",
                              "reason": "Bill text PDF not retrievable or has no extractable text."})
                print(f"{'':16s}      exclude: no text", flush=True)
                continue
            text, content = fetched
            result = screen(CORPUS, title, f"State: {state}\nBill: {bill['bill']}\n"
                                           f"Enacted: {bill['enacted_year']}\n\n{screening_text(text)}",
                            max_chars=EXCERPT_CHARS + 500)
            decision = "include" if result["eligible"] else "exclude"
            log_decision({**base, "decision": decision, "criterion": result["criterion"],
                          "reason": result["reason"], "model": result["model"]})
            if not result["eligible"]:
                print(f"{'':16s}      exclude: {result['criterion']}", flush=True)
                continue
            doc_id = f"LEG-{next_id:03d}"
            dest = RAW_DIR / CORPUS / f"{doc_id}.pdf"
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content)  # original downloaded bytes
            add_to_manifest({"doc_id": doc_id, "title": title, "corpus": CORPUS,
                             "date": bill["enacted_year"], "source_url": url, "state": state,
                             "search_group": "", "file": str(dest.relative_to(ROOT)),
                             "sha256": sha256_bytes(content)})
            next_id += 1
            chosen = doc_id
            print(f"{state:16s} SELECTED {doc_id}  {bill['bill']} ({bill['enacted_year']})",
                  flush=True)
            break
        if not chosen:
            missing.append(state)
            print(f"{state:16s} NO ELIGIBLE DOCUMENT", flush=True)
    print(f"\nStates without an eligible document: {', '.join(missing) or 'none'}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "inventory":
        build_inventory()
    elif cmd == "select":
        select()
    else:
        sys.exit(__doc__)
