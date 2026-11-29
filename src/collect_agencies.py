"""State educational agency corpus: PDF and Word documents from each state education
department's early literacy (or reading) page and from the state's teacher reading
licensure or certification sources (README 2.4).

Usage:
    uv run src/collect_agencies.py inventory       # read each page and list its links
    uv run src/collect_agencies.py select [state]  # screen each state's links in seeded order

Pages on sites that refuse automated requests, or show a bot check, are read from their
Internet Archive copy, and so are the documents on those sites. Every request first checks
the site's robots.txt. A state's web pages (the licensure pages themselves and linked
pages) are screened only when none of its documents is eligible, and the run stops at a
state with nothing eligible. Minnesota's education department site disallows all crawlers but
named search engines, so its literacy document was downloaded by hand.
"""

from __future__ import annotations

import html as h
import json
import re
import sys
import time
import urllib.robotparser
from urllib.parse import quote, urljoin, urlparse

import trafilatura

from atlas.common import INVENTORY_DIR, RAW_DIR, ROOT, http_get, normalize_url, now_iso

INVENTORY = INVENTORY_DIR / "agencies" / "agency_pages.json"
PAGE_CACHE = RAW_DIR / "agencies" / "pages"
ARCHIVE = "https://web.archive.org/web/2026/"  # closest 2026 snapshot

# Each state's education department page on early literacy, the science of reading, or its
# K-3 reading law; True = read from the Internet Archive (the site refused requests).
PAGES = {
    "alabama": ("https://www.alabamaachieves.org/content-areas-specialty/english-language-arts/", False),
    "alaska": ("https://education.alaska.gov/akreads", False),
    "arizona": ("https://www.azed.gov/scienceofreading", True),
    "arkansas": ("https://dese.ade.arkansas.gov/Offices/learning-services/rise-arkansas", True),
    "california": ("https://www.cde.ca.gov/ci/cl/", True),
    "colorado": ("https://ed.cde.state.co.us/coloradoliteracy", False),
    "connecticut": ("https://portal.ct.gov/sde/academic-office/center-for-literacy-research-and-reading-success", False),
    "delaware": ("https://education.delaware.gov/educators/academic-support/standards-and-instruction/digital-de/instructional-resources/early-literacy/", True),
    "florida": ("https://www.fldoe.org/academics/standards/just-read-fl/", True),
    "georgia": ("https://gadoe.org/learning/literacy-dyslexia/", False),
    "hawaii": ("https://learningdesign.hawaiipublicschools.org/standards-based-content/english-language-arts-ela", False),
    "idaho": ("https://www.sde.idaho.gov/about-us/departments/content-and-curriculum/early-literacy/", False),
    "illinois": ("https://www.isbe.net/literacyplan", False),
    "indiana": ("https://www.in.gov/doe/students/indiana-academic-standards/literacy-development", False),
    "iowa": ("https://educate.iowa.gov/pk-12/standards/instruction/literacy", False),
    "kansas": ("https://www.ksde.gov/student-success/resources-by-subject-area/structured-literacy", False),
    "kentucky": ("https://www.education.ky.gov/curriculum/EarlyLiteracy/Pages/default.aspx", False),
    "louisiana": ("https://www.louisianabelieves.com/academics/louisiana-literacy", False),
    "maine": ("https://www.maine.gov/doe/learning/foundational/literacy", False),
    "maryland": ("https://marylandpublicschools.org/programs/Pages/ELA/index.aspx", True),
    "massachusetts": ("https://www.doe.mass.edu/massliteracy/", False),
    "michigan": ("https://www.michigan.gov/mde/services/academic-standards/literacy", False),
    "mississippi": ("https://mdek12.org/literacy/", False),
    "missouri": ("https://dese.mo.gov/college-career-readiness/literacy", False),
    "montana": ("https://opi.mt.gov/Educators/Teaching-Learning/Literacy-Programs/Early-Literacy-Resources", False),
    "nebraska": ("https://www.education.ne.gov/nebraskareads/", False),
    "nevada": ("https://doe.nv.gov/offices/office-of-teaching-and-learning/read-by-grade-3", False),
    "new-hampshire": ("https://www.education.nh.gov/who-we-are/division-of-learner-support/bureau-of-instructional-support/screening-and-intervention-dyslexia", True),
    "new-jersey": ("https://www.nj.gov/education/lear/", False),
    "new-mexico": ("https://web.ped.nm.gov/bureaus/literacy-humanities/", True),
    "new-york": ("https://www.nysed.gov/standards-instruction/literacy-initiative", True),
    "north-carolina": ("https://www.dpi.nc.gov/districts-schools/classroom-resources/early-learning-read-achieve/read-achieve", False),
    "north-dakota": ("https://www.nd.gov/dpi/north-dakota-science-reading", False),
    "ohio": ("https://education.ohio.gov/Topics/Learning-in-Ohio/Literacy/The-Science-of-Reading", False),
    "oklahoma": ("https://oklahoma.gov/education/services/literacy-policy-and-programs.html", False),
    "oregon": ("https://www.oregon.gov/ode/educator-resources/standards/ela/pages/early-literacy.aspx", False),
    "pennsylvania": ("https://www.pa.gov/agencies/education/programs-and-services/instruction/elementary-and-secondary-education/curriculum/english-language-arts/act-135", False),
    "rhode-island": ("https://ride.ri.gov/instruction-assessment/literacy/rhode-island-right-read-act", False),
    "south-carolina": ("https://ed.sc.gov/instruction/early-learning-and-literacy/", False),
    "south-dakota": ("https://doe.sd.gov/literacy/", False),
    "tennessee": ("https://www.tn.gov/education/reading-360.html", True),
    "texas": ("https://tea.texas.gov/academics/early-childhood-education/reading", True),
    "utah": ("https://www.schools.utah.gov/curr/englishlanguagearts/", False),
    "vermont": ("https://education.vermont.gov/learning/read-vermont", False),
    "virginia": ("https://www.doe.virginia.gov/teaching-learning-assessment/k-12-standards-instruction/english-reading-literacy/literacy/virginia-literacy-act", True),
    "washington": ("https://ospi.k12.wa.us/student-success/resources-subject-area/english-language-arts", False),
    "west-virginia": ("https://wvde.us/academics/early-elementary-education/third-grade-success-act/", False),
    "wisconsin": ("https://dpi.wi.gov/wi-reads", False),
    "wyoming": ("https://edu.wyoming.gov/educators/language-literacy/wyoming-comprehensive-language-literacy-plan-wcllp/early-conventional-literacy/", False),
}

# Each state's teacher reading licensure or certification source (the department or the
# state's teacher licensing board): a page whose document links are added, or a document
# added directly (with its title). True = read from the Internet Archive.
LICENSURE = {
    "alabama": [("https://www.alabamaachieves.org/wp-content/uploads/2025/04/AMEND_20250407_290-3-3-Teacher-Education-Professional-Services_V1.0.pdf", False,
                 "Amendment 290-3-3: Teacher Education - Professional Services")],
    "alaska": [("https://education.alaska.gov/endorsements", False, None)],
    "arizona": [("https://www.azed.gov/educator-certification/literacy-k-5-endorsement", True, None)],
    "arkansas": [("https://dese.ade.arkansas.gov/Offices/educator-effectiveness/licensure/licensure-assessments", True, None)],
    "california": [("https://www.ctc.ca.gov/educator-prep/literacy-and-reading-instruction", False, None),
                   ("https://docs.ctc.ca.gov/Document/Download/30429", False,
                    "PK-3 Early Childhood Education Specialist Instruction Credential Handbook")],
    "colorado": [("https://ed.cde.state.co.us/coloradoliteracy/readactteacher-administratortraining/teacher-training", False, None)],
    "connecticut": [("https://portal.ct.gov/-/media/sde/certification/guides/assess_for_cert.pdf", False,
                     "Assessments for Certification")],
    "delaware": [("https://regulations.delaware.gov/AdminCode/title14/1500/1519.pdf", False,
                  "1519 Elementary Teacher")],
    "florida": [("https://www.fldoe.org/academics/standards/just-read-fl/reading-pathways.stml", True, None),
                ("https://www.fldoe.org/file/7502/FLReadEndorseComp22.pdf", True,
                 "Florida Reading Endorsement Competencies 2022")],
    "georgia": [("https://www.gapsc.com/Rules/Current/EducatorPreparation/505-3-.03.pdf", False,
                 "505-3-.03 Foundations of Reading, Literacy, and Language"),
                ("https://www.gapsc.com/EducatorPreparation/Resources/Downloads/GaPSC%20Foundations%20of%20Reading%20Implementation%20Guide%20for%20EPPs%20v1.2%20July%202023.pdf", False,
                 "Foundations of Reading, Literacy, and Language Implementation Guide for EPPs")],
    "hawaii": [("https://hawaiiteacherstandardsboard.org/content/wp-content/uploads/HTSB_Licensure_Tests_List_4_24_2020-1.pdf", False,
                "HTSB Licensure Tests")],
    "idaho": [("https://www.sde.idaho.gov/about-us/departments/content-and-curriculum/literacy/", False, None)],
    "illinois": [("https://www.isbe.net/Documents/reading_requirements.pdf", False,
                  "Reading Credentials: Requirements and Duties"),
                 ("https://www.isbe.net/Documents/FAQ-Illinois-Comprehensive-Literacy-Plan.pdf", False,
                  "FAQ: Illinois Comprehensive Literacy Plan")],
    "indiana": [("https://www.in.gov/doe/files/Science-of-Reading-Early-Childhood_Elementary_Exceptional-Needs-FINAL.pdf", False,
                 "Early Literacy Preparation: Science of Reading (Early Childhood, Elementary, Exceptional Needs)")],
    "iowa": [("https://boee.iowa.gov/endorsement/k-6-teacher-elementary-classroom", False, None)],
    "kansas": [("https://www.ksde.gov/licensure/teacher-licensure/science-of-reading-licensure-requirements", False, None)],
    "kentucky": [("https://www.education.ky.gov/curriculum/standards/kyacadstand/Documents/SB_9_(2022)_Implementation_Timeline-Read_to_Succeed.pdf", False,
                  "Senate Bill 9 (2022) Implementation Timeline - Read to Succeed")],
    "louisiana": [("https://doe.louisiana.gov/docs/default-source/teaching/policy-implementation-timeline.pdf?sfvrsn=107a61e1_6", False,
                   "Educator Talent and Workforce Development: Policy Implementation Timeline")],
    "maine": [("https://www.maine.gov/doe/sites/maine.gov.doe/files/inline-files/State%20Board%20-%20Chapter%20115%20Part%202%20Amended%20-%205.14.2025.pdf", False,
               "Chapter 115 Part II: Requirements for Specific Certificates and Endorsements")],
    "maryland": [("https://marylandpublicschools.org/about/Pages/DEE/Certification/Reading-Requirements.aspx", True, None)],
    "massachusetts": [("https://www.doe.mass.edu/mtel/testrequire.html", False, None)],
    "michigan": [("https://www.michigan.gov/mde/services/ed-serv/ed-cert/cert-guidance/becoming-a-teacher/reading-coursework-requirements", False, None),
                 ("https://www.michigan.gov/mde/-/media/Project/Websites/mde/educator_services/prep/standards/approved_lower_elementary_pk3_education_preparation_standards.pdf", False,
                  "Standards for the Preparation of Teachers of Lower Elementary (PK-3) Education")],
    "minnesota": [("https://mn.gov/pelsb/current-educators/trainings/reading/", False, None),
                  ("https://mn.gov/pelsb/assets/Reading%20Requirement%20for%20Licensure%20Renewal%20-%20Recommendation%20to%20Rescind_tcm1113-419469.pdf", False,
                   "Reading Requirement for Licensure Renewal")],
    "mississippi": [("https://www.mdek12.org/wp-content/uploads/sites/17/2026/11/Guidelines_for_Mississippi_Educator_Licensure_K-12_November_2026.pdf", False,
                     "Guidelines for Mississippi Educator Licensure K-12 (November 2026)")],
    "missouri": [("https://dese.mo.gov/educator-quality/upcoming-praxis-changes", False, None)],
    "montana": [("https://opi.mt.gov/Portals/182/Page%20Files/Licensure/Ch57_from%20BPE-Agenda-Packet-March-FINAL.pdf", False,
                 "Chapter 57 Educator Licensure (MAR Notice No. 10-57-289)")],
    "nebraska": [("https://www.education.ne.gov/wp-content/uploads/2025/09/Legislative-copy-Rule-20-9-5-25.pdf", False,
                  "Title 92 Chapter 20: Approval of Educator Preparation Programs")],
    "nevada": [("https://doe.nv.gov/educator-licensure/elementary-school-licenses/", False, None)],
    "new-hampshire": [("https://www.education.nh.gov/news/launching-leaning-literacy-initiative", True, None)],
    "new-jersey": [("https://www.nj.gov/education/certification/teachers/endorsementsinstr/pdf/1001.pdf", False,
                    "Teacher of Elementary School K-6 Certificate"),
                   ("https://www.nj.gov/education/certification/edsrvs/endorsementsedsrvs/3320.shtml", False, None)],
    "new-mexico": [("https://web.ped.nm.gov/bureaus/licensure/licensure-requirements/elementary-license-k-8/", True, None)],
    "new-york": [("https://nysed.gov/general-and-program-specific-requirements-childhood-education-teacher-certification", True, None)],
    "north-carolina": [("https://www.dpi.nc.gov/documents/sbe/licensure-rule-revisions-compiled-final/open", False,
                        "Licensure Rule Revisions")],
    "north-dakota": [("https://www.nd.gov/espb/licensure/reading-competencies-house-bill-1231", False, None),
                     ("https://www.nd.gov/espb/sites/www/files/documents/Final-Reading-Standards-Adoption.pdf", False,
                      "Knowledge and Practice Standards for Teachers of Reading")],
    "ohio": [("https://education.ohio.gov/Topics/Learning-in-Ohio/Literacy/Reading-Competencies", False, None)],
    "oklahoma": [("https://oklahoma.gov/education/services/teacher-certification/educator-resources/certification-assessments.html", False, None)],
    "oregon": [("https://www.oregon.gov/tspc/LIC/Documents/Test%20Guide%20Table_9.2026.pdf", False,
                "Testing for Teaching License Endorsements")],
    "pennsylvania": [("https://www.pa.gov/content/dam/copapwp-pagov/en/education/documents/instruction/curriculum/ela/act-135-resources/structured%20literacy%20update%20january%202026.pdf", False,
                      "Structured Literacy Updates January 2026"),
                     ("https://www.pa.gov/content/dam/copapwp-pagov/en/stateboard/documents/structured%20literacy%20competencies%20program%20framework%20guidelines.pdf", False,
                      "Structured Literacy Program Framework Guidelines")],
    "rhode-island": [("https://ride.ri.gov/sites/g/files/xkgbur806/files/Portals/0/Uploads/Documents/Teachers-and-Administrators-Excellent-Educators/Educator-Certification/PrepRI/EPP_R2RAct_Guidelines.pdf", False,
                      "Right to Read Act Guidelines for Educator Preparation Providers")],
    "south-carolina": [("https://ed.sc.gov/educators/certification/r2s/", False, None)],
    "south-dakota": [("https://doe.sd.gov/certification/documents/SDTests.pdf", False,
                      "Approved South Dakota State-Designated Pedagogy and Content Tests")],
    "tennessee": [("https://www.tn.gov/content/dam/tn/education/licensure/Licensure_Assessments_Guidance.pdf", True,
                   "Licensure Assessments Guidance")],
    "texas": [("https://tea.texas.gov/educators/certification/educator-testing/required-and-replacement-test-chart-2.pdf", True,
               "Required Test Chart for Texas Certification")],
    "utah": [("https://schools.utah.gov/licensing/licensingfiles/UFORA%20Assessment%20Options.pdf", False,
              "UFORA Assessment Options")],
    "vermont": [("https://education.vermont.gov/sites/aoe/files/documents/edu-vermont-testing-requirements-for-educator-licensure.pdf", False,
                 "Vermont Testing Requirements for Educator Licensure")],
    "virginia": [("https://www.doe.virginia.gov/teaching-learning-assessment/teaching-in-virginia/teacher-licensure/index-of-required-teacher-training", True, None)],
    "washington": [("https://www.pesb.wa.gov/preparation-programs/standards/endorsement-competencies/reading/", False, None)],
    "west-virginia": [("https://wvde.us/media/8381/attachment-e-081325pdf", False,
                       "West Virginia Licensure Testing Directory (August 2025)")],
    "wisconsin": [("https://dpi.wi.gov/sites/default/files/imce/tepdl/pdf/TestingRequirements_EPP.pdf", False,
                   "Wisconsin Testing Requirements for Educator Preparation Programs")],
    "wyoming": [("https://wyomingptsb.com/licensure/testing-requirements/", False, None)],
}

# robots.txt on education.mn.gov disallows all crawlers but named search engines.
MANUAL = {
    "minnesota": {
        "source_url": "https://education.mn.gov/mdeprod/idcplg?IdcService=GET_FILE&dDocName=prod082303"
                      "&RevisionSelectionMethod=latestReleased&Rendition=primary",
        "anchor": "READ Act: K-3 Universal and Dyslexia Literacy Screening Tool Review Criteria and Process",
        "file": "data/manual/agencies/idcplg.pdf",
    },
}

ARCH = re.compile(r"^(?:https?://web\.archive\.org)?/web/\d+[a-z_]*/", re.I)
ANCHOR = re.compile(r"""<a\b[^>]*?href\s*=\s*["']([^"']+)["'][^>]*>(.*?)</a>""", re.S | re.I)
MD_LINK = re.compile(r"\[([^\]]*)\]\(<?((?:[^()\s<>]|\([^()\s]*\))+)>?\)")  # URLs may hold (...)
BODY_START = [r"<main\b", r'role="main"', r'id="main-content"', r'id="maincontent"', r'id="main"',
              r'class="[^"]*region-content', r'id="content"']
SKIP_HOST = ("facebook.com", "twitter.com", "x.com", "instagram.com", "linkedin.com",
             "youtube.com", "youtu.be", "vimeo.com", "forms.office.com", "forms.gle",
             "surveymonkey.com", "govdelivery.com", "pinterest.com", "flickr.com", "tiktok.com",
             "legislature", "legis.", "leg.state", "capitol.", "palegis", "legiscan", "akleg.gov",
             "revisor.", "ilga.gov", "iga.in.gov")
SKIP_URL = ("docs.google.com/forms", ".xlsx", ".xls", ".csv", ".jpg", ".jpeg", ".png", ".gif",
            ".zip", ".mp4", ".mp3")

_robots: dict[str, urllib.robotparser.RobotFileParser] = {}


def allowed(url: str) -> bool:
    host = "/".join(url.split("/")[:3])
    if host not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            r = http_get(host + "/robots.txt", timeout=(10, 20), retries=2)
            rp.parse(r.text.splitlines() if r.status_code == 200 else [])
        except Exception:
            rp.parse([])
        _robots[host] = rp
    return _robots[host].can_fetch("*", url)


def _body(s: str) -> str:
    i = next((m.start() for p in BODY_START for m in [re.search(p, s, re.I)] if m), 0)
    s = s[i:]
    j = re.search(r"<footer\b", s, re.I)
    s = s[: j.start()] if j else s
    return re.sub(r"<(nav|header|aside)\b.*?</\1>", " ", s, flags=re.S | re.I)


def page_links(s: str, page: str) -> tuple[str, list[dict]]:
    """Links in the page's main content (trafilatura, favoring recall); if it finds fewer
    than 3, every link in the page body; if the body has none, every link on the page."""
    s = (s.replace('\\"', '"').replace("\\/", "/").replace("\\u003c", "<")
          .replace("\\u003e", ">").replace("\\u0026", "&"))  # links inside page scripts
    s = re.sub(r"""<img\b[^>]*?alt\s*=\s*["']([^"']*)["'][^>]*>""", r" \1 ", s, flags=re.I)
    text = trafilatura.extract(s, include_links=True, favor_recall=True) or ""
    pairs, method = [(u, a) for a, u in MD_LINK.findall(text)], "main text"
    if len(pairs) < 3:
        pairs, method = ANCHOR.findall(_body(s)), "page body"
    if not pairs:
        pairs, method = ANCHOR.findall(s), "whole page"
    links, seen = [], {normalize_url(page)}
    for href, txt in pairs:
        href = ARCH.sub("", h.unescape(href).strip())
        if href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        txt = re.sub(r"<[^>]+>|\s+", " ", h.unescape(txt)).replace("​", "").strip()
        url = urljoin(page, href)
        if not txt or not url.startswith("http"):
            continue
        if any(k in urlparse(url).netloc for k in SKIP_HOST) or any(k in url.lower() for k in SKIP_URL):
            continue
        u = normalize_url(url.split("#")[0])
        if u in seen or urlparse(u).path in ("", "/"):
            continue
        seen.add(u)
        links.append({"source_url": u, "anchor": txt[:200], "host": urlparse(u).netloc,
                      "pdf": ".pdf" in u.lower()})
    return method, links


DOC_URL = re.compile(r"\.(pdf|docx?)(\?|$)|/download|/Document/Download|attachment-|/open$", re.I)


def _get_page(url: str, via_archive: bool, cache) -> str | None:
    if not cache.exists():
        if not allowed(url):
            print(f"   robots.txt disallows {url}")
            return None
        if via_archive:
            got = _archived(url)
            if isinstance(got, str):
                print(f"   {got} {url}")
                return None
            cache.write_bytes(got)
        else:
            time.sleep(1)
            resp = http_get(url, timeout=(15, 60), retries=2)
            if resp.status_code != 200:
                print(f"   HTTP {resp.status_code} {url}")
                return None
            cache.write_bytes(resp.content)
    return cache.read_text(encoding="utf-8", errors="replace")


def _from_page(url: str, via_archive: bool, cache, source: str) -> list[dict]:
    s = _get_page(url, via_archive, cache)
    if s is None:
        return []
    _, links = page_links(s, url)
    host = urlparse(url).netloc
    return [{**l, "source": source, "page": url, "archive": via_archive and l["host"] == host}
            for l in links]


def build_inventory() -> None:
    """Document links from each state's literacy page and its teacher reading licensure
    sources. Every link is kept here; select() screens only PDF and Word documents."""
    PAGE_CACHE.mkdir(parents=True, exist_ok=True)
    states = {}
    for slug in sorted(set(PAGES) | set(LICENSURE) | set(MANUAL)):
        links = []
        if slug in PAGES:
            page, via_archive = PAGES[slug]
            links += _from_page(page, via_archive, PAGE_CACHE / f"{slug}.html", "literacy page")
        for i, (url, via_archive, title) in enumerate(LICENSURE.get(slug, []), start=1):
            if title:
                links.append({"source_url": normalize_url(url), "anchor": title,
                              "host": urlparse(url).netloc, "pdf": ".pdf" in url.lower(),
                              "source": "licensure document", "page": "", "archive": via_archive})
            else:
                found = _from_page(url, via_archive, PAGE_CACHE / f"{slug}-licensure-{i}.html",
                                   "licensure page")
                if found or (PAGE_CACHE / f"{slug}-licensure-{i}.html").exists():
                    links.append({"source_url": normalize_url(url), "anchor": "", "host": urlparse(url).netloc,
                                  "pdf": False, "source": "licensure page itself", "page": "",
                                  "archive": via_archive})
                links += found
        if slug in MANUAL:
            doc = MANUAL[slug]
            links.append({**doc, "host": urlparse(doc["source_url"]).netloc,
                          "pdf": doc["file"].endswith(".pdf"), "source": "saved by hand",
                          "page": "", "archive": False})
        seen, uniq = set(), []
        for l in links:
            if l["source_url"] not in seen:
                seen.add(l["source_url"]); uniq.append(l)
        states[slug] = {"page": PAGES.get(slug, ("",))[0],
                        "licensure": [u for u, _, _ in LICENSURE.get(slug, [])], "links": uniq}
        docs = sum(bool(l["pdf"] or DOC_URL.search(l["source_url"])) for l in uniq)
        lic = sum(l["source"].startswith("licensure") for l in uniq)
        print(f"{slug:15s} {len(uniq):3d} links  {docs:3d} document-like  {lic:3d} licensure", flush=True)
    INVENTORY.parent.mkdir(parents=True, exist_ok=True)
    INVENTORY.write_text(json.dumps({"built_at": now_iso(), "states": states},
                                    indent=1, ensure_ascii=False))
    print(f"\n{len(states)} states, {sum(len(s['links']) for s in states.values())} links -> {INVENTORY}")


CORPUS = "agency"
PREFIX = "AGY"
FETCH_DELAY = 2
MIN_TEXT_CHARS = 1000


ARCHIVE_DELAY = 8  # the Internet Archive rate-limits fast clients
ARCHIVE_BACKOFF = 60


def _archive_get(url: str):
    for attempt in range(4):
        time.sleep(ARCHIVE_DELAY)
        try:
            resp = http_get(url, timeout=(20, 90), retries=2)
        except Exception:
            resp = None
        if resp is not None and resp.status_code != 429:
            return resp
        time.sleep(ARCHIVE_BACKOFF * (attempt + 1))
    return resp


def _archived(url: str) -> bytes | str:
    """Original bytes of the Internet Archive snapshot closest to 2026-01-01."""
    resp = _archive_get("https://archive.org/wayback/available?url=" + quote(url, safe="")
                        + "&timestamp=20260101")
    if resp is None:
        return "No response from the Internet Archive."
    try:
        snap = resp.json().get("archived_snapshots", {}).get("closest") or {}
    except ValueError:
        snap = {}
    if not snap.get("available"):
        return "No Internet Archive snapshot (site refuses direct requests)."
    raw = re.sub(r"/web/(\d+)/", r"/web/\1id_/", snap["url"], count=1)
    resp = _archive_get(raw)
    if resp is None or resp.status_code != 200 or not resp.content:
        return f"Internet Archive HTTP {getattr(resp, 'status_code', 'no response')}."
    return resp.content


def _docx_text(content: bytes) -> str:
    import io, zipfile
    with zipfile.ZipFile(io.BytesIO(content)) as z:
        xml = z.read("word/document.xml").decode("utf-8", "replace")
    xml = re.sub(r"</w:p>", "\n", xml)
    return h.unescape(re.sub(r"<[^>]+>", "", xml))


WEB_PAGE = "Web page, not a document."


def _fetch(link: dict, pages: bool = False) -> tuple[str, bytes, str] | str:
    """Return (text, original bytes, extension) for a PDF or Word document, or the reason
    it is not used. Web pages are used only when pages=True (the state has no eligible
    document)."""
    import pymupdf
    url = link["source_url"]
    if link.get("file"):
        content = (ROOT / link["file"]).read_bytes()
    else:
        if not allowed(url):
            return "robots.txt disallows this URL."
        if link.get("archive"):
            got = _archived(url)
            if isinstance(got, str):
                return got
            content = got
        else:
            time.sleep(FETCH_DELAY)
            try:
                resp = http_get(url, timeout=(10, 60), retries=2)
            except Exception:
                return "No response from the server."
            if resp.status_code != 200 or not resp.content:
                return f"HTTP {resp.status_code}."
            content = resp.content
    if content.startswith(b"%PDF"):
        try:
            with pymupdf.open(stream=content, filetype="pdf") as doc:
                text = "\n".join(page.get_text() for page in doc)
        except Exception:
            return "PDF could not be read."
        ext = "pdf"
    elif content.startswith(b"PK") and b"word/" in content[:4000]:
        try:
            text = _docx_text(content)
        except Exception:
            return "Word document could not be read."
        ext = "docx"
    elif b"<html" in content[:5000].lower() or b"<!doctype" in content[:500].lower():
        if not pages:
            return WEB_PAGE
        text = trafilatura.extract(content.decode("utf-8", "replace")) or ""
        ext = "html"
    else:
        return "Not a PDF or Word document."
    if len(text.strip()) < MIN_TEXT_CHARS:
        return "Fewer than 1,000 characters of extractable text."
    return text, content, ext


def select(only_state: str | None = None) -> None:
    """For each state, screen its links in seeded order; keep the first eligible."""
    from atlas.common import (add_to_manifest, log_decision, read_log, read_manifest,
                              seeded_order, sha256_bytes)
    from atlas.screen import screen  # needs OPENAI_API_KEY

    states = json.loads(INVENTORY.read_text())["states"]
    logged = {(r["stratum"], r["source_url"]) for r in read_log() if r["corpus"] == CORPUS}
    for slug in sorted(states):
        if only_state and slug != only_state:
            continue
        name = slug.replace("-", " ").title()
        if any(r["corpus"] == CORPUS and r["state"] == name for r in read_manifest()):
            continue
        info = states[slug]
        links = list(enumerate(seeded_order(info["links"]), start=1))
        print(f"== {name}: {len(links)} links", flush=True)
        chosen, web = None, []
        # Pass 1: PDF and Word documents. Pass 2, only if none is eligible: web pages.
        for pages, todo in ((False, [(r, l, None) for r, l in links]), (True, None)):
            for rank, link, got in (todo if todo is not None else web):
                url = link["source_url"]
                if (name, url) in logged:
                    continue
                base = {"corpus": CORPUS, "stratum": name, "rank": rank, "source_url": url,
                        "title": link["anchor"]}
                got = got or _fetch(link, pages=True)
                if not pages and not isinstance(got, str) and got[2] == "html":
                    web.append((rank, link, got))  # kept for pass 2
                    continue
                if isinstance(got, str):
                    log_decision({**base, "decision": "exclude", "criterion": "accessible full text",
                                  "reason": got, "model": ""})
                    print(f"   #{rank:<3d} no text   {got[:30]:30s} {url[:70]}", flush=True)
                    continue
                text, content, ext = got
                header = (f"State: {name}\nSource host: {link['host']}\n"
                          f"Found via: {link['source']}"
                          + (f" {link['page']}" if link.get("page") else "") + "\n"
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
            if chosen:
                break
            if not pages and web:
                print(f"   no eligible document; screening {len(web)} web pages", flush=True)
        if chosen is None:
            print(f"   NONE ELIGIBLE for {name}: stopping.", flush=True)
            sys.exit(1)
        link, content, ext = chosen
        ids = [int(r["doc_id"].split("-")[1]) for r in read_manifest() if r["corpus"] == CORPUS]
        doc_id = f"{PREFIX}-{max(ids, default=0) + 1:03d}"
        dest = RAW_DIR / "agencies" / f"{doc_id}.{ext}"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)
        add_to_manifest({"doc_id": doc_id, "title": link["anchor"], "corpus": CORPUS, "date": "",
                         "source_url": link["source_url"], "state": name,
                         "search_group": link["source"], "file": str(dest.relative_to(ROOT)),
                         "sha256": sha256_bytes(content)})
        print(f"   INCLUDE {doc_id}  {link['anchor'][:60]}  {link['source_url'][:70]}", flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "inventory":
        build_inventory()
    elif cmd == "select":
        select(sys.argv[2] if len(sys.argv) > 2 else None)
    else:
        print(__doc__)
