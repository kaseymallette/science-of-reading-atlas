"""Shared helpers for document collection (README Section 2)."""

from __future__ import annotations

import csv
import hashlib
import random
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import requests

SEED = 42
ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
INVENTORY_DIR = DATA / "inventory"
RAW_DIR = DATA / "raw"
MANIFEST = DATA / "manifest.csv"
SCREENING_LOG = DATA / "screening_log.csv"

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/130.0 Safari/537.36 science-of-reading-atlas/0.1"
)

MANIFEST_FIELDS = [
    "doc_id", "title", "corpus", "date", "source_url", "state", "search_group", "file", "sha256",
]
LOG_FIELDS = [
    "corpus", "stratum", "rank", "source_url", "title",
    "decision", "criterion", "reason", "model", "screened_at",
]

TRACKING_PARAMS = {"fbclid", "gclid", "mc_cid", "mc_eid", "ref", "cmp", "intcmp"}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def normalize_url(url: str) -> str:
    """Normalize a URL per README 2.5: https, lowercase host, no trailing slash,
    no fragment, no tracking parameters."""
    url = url.strip()
    if url.lower().startswith("doi:"):
        url = "https://doi.org/" + url[4:]
    parts = urlsplit(url)
    host = parts.netloc.lower()
    if host in {"dx.doi.org", "www.doi.org"}:
        host = "doi.org"
    path = parts.path.rstrip("/")
    if host == "doi.org":
        path = path.lower()  # DOIs are case-insensitive
    query = urlencode(
        [
            (k, v)
            for k, v in parse_qsl(parts.query, keep_blank_values=True)
            if not k.lower().startswith("utm_") and k.lower() not in TRACKING_PARAMS
        ]
    )
    return urlunsplit(("https", host, path, query, ""))


def seeded_order(items: list[dict], key: str = "source_url") -> list[dict]:
    """Sort by normalized source URL, then shuffle with a fresh random.Random(42)."""
    ordered = sorted(items, key=lambda d: d[key])
    random.Random(SEED).shuffle(ordered)
    return ordered


def dedupe(items: list[dict], key: str = "source_url") -> list[dict]:
    seen: set[str] = set()
    out = []
    for item in items:
        if item[key] not in seen:
            seen.add(item[key])
            out.append(item)
    return out


def http_get(url: str, *, params=None, timeout=60, retries=4, **kwargs) -> requests.Response:
    headers = {"User-Agent": USER_AGENT, **kwargs.pop("headers", {})}
    for attempt in range(retries):
        try:
            resp = requests.get(url, params=params, headers=headers, timeout=timeout, **kwargs)
        except requests.RequestException:
            if attempt == retries - 1:
                raise
        else:
            if resp.status_code not in (429, 500, 502, 503, 504):
                return resp
            if attempt == retries - 1:
                return resp
        time.sleep(2 ** attempt * 2)
    raise RuntimeError("unreachable")


def _read_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _append_csv(path: Path, fields: list[str], row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        if new:
            writer.writeheader()
        writer.writerow({k: row.get(k, "") for k in fields})


def read_log() -> list[dict]:
    return _read_csv(SCREENING_LOG)


def log_decision(row: dict) -> None:
    _append_csv(SCREENING_LOG, LOG_FIELDS, {"screened_at": now_iso(), **row})


def sha256_bytes(data: bytes) -> str:
    """SHA-256 of the original downloaded file, before any preprocessing."""
    return hashlib.sha256(data).hexdigest()


def migrate_manifest() -> None:
    """Rewrite the manifest with the current columns, filling any missing sha256
    from the saved raw file (saved byte-for-byte as downloaded)."""
    rows = _read_csv(MANIFEST)
    if not rows or list(rows[0].keys()) == MANIFEST_FIELDS:
        return
    for row in rows:
        if not row.get("sha256") and row.get("file"):
            row["sha256"] = sha256_bytes((ROOT / row["file"]).read_bytes())
    with MANIFEST.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS)
        writer.writeheader()
        writer.writerows({k: r.get(k, "") for k in MANIFEST_FIELDS} for r in rows)


def read_manifest() -> list[dict]:
    migrate_manifest()
    return _read_csv(MANIFEST)


def write_manifest(rows: list[dict]) -> None:
    with MANIFEST.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS)
        writer.writeheader()
        writer.writerows({k: r.get(k, "") for k in MANIFEST_FIELDS} for r in sorted(rows, key=manifest_key))


CORPUS_ORDER = {"LEG": 0, "SCH": 1, "SCC": 2, "PRS": 3, "PNP": 4, "CRT": 5, "LIT": 5}


def manifest_key(row: dict) -> tuple:
    prefix, _, num = row["doc_id"].partition("-")
    return (CORPUS_ORDER.get(prefix, 9), prefix, int(num) if num.isdigit() else 0)


def add_to_manifest(row: dict) -> None:
    """Add a row and keep the manifest grouped by corpus, in doc_id order."""
    rows = read_manifest() + [row]
    write_manifest(rows)
