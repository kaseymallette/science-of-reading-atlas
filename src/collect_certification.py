"""State educational agency corpus: one teacher reading/literacy certification document
per state (README 2.4), chosen by hand from the state education department or teacher
licensing board. Where a state publishes no document, its web page is used.

Usage:
    uv run src/collect_certification.py   # download any missing file and add all 50 to the manifest
"""

from __future__ import annotations

import sys
from urllib.parse import urlparse

from atlas.common import RAW_DIR, ROOT, add_to_manifest, read_manifest, sha256_bytes
from collect_agencies import _fetch

CORPUS = "certification"
PREFIX = "CRT"
FOLDER = RAW_DIR / "certification"

# state: (url, read from the Internet Archive, title)
DOCUMENTS = {
    "alabama": ("https://www.alabamaachieves.org/wp-content/uploads/2025/09/StateSuperIn_Memo_20250923_FY-2083_Modification-of-Required-Foundations-of-Reading-Test-for-Initial-Certification_v1-0.pdf",
        False, "Modification of Required Foundations of Reading Test for Initial Certification (memo)"),
    "alaska": ("https://education.alaska.gov/akreads/2025-06-30_Alaska_Reads_Act_Endorsement_Guidance.pdf",
        False, "Alaska Reads Act Endorsement Guidance"),
    "arizona": ("https://www.azed.gov/sites/default/files/2023/11/Literacy%20FAQ.pdf",
        True, "Literacy Endorsement FAQ"),
    "arkansas": ("https://dese.ade.arkansas.gov/Offices/educator-effectiveness/licensure/licensure-assessments",
        True, "Licensure Assessments (web page)"),
    "california": ("https://docs.ctc.ca.gov/Document/Download/30429",
        False, "PK-3 Early Childhood Education Specialist Instruction Credential Handbook"),
    "colorado": ("https://ed.cde.state.co.us/coloradoliteracy/readactteacher-administratortraining/teacher-training",
        False, "READ Act Teacher Training (web page)"),
    "connecticut": ("https://portal.ct.gov/-/media/sde/certification/guides/assess_for_cert.pdf",
        False, "Assessments for Certification"),
    "delaware": ("https://education.delaware.gov/wp-content/uploads/2023/07/de_delivers_strong_early_readers_guide.pdf",
        False, "Delaware Delivers Strong Early Readers"),
    "florida": ("https://www.fldoe.org/file/7502/FLReadEndorseComp22.pdf",
        True, "Florida Reading Endorsement Competencies 2022"),
    "georgia": ("https://www.gapsc.com/Rules/Current/EducatorPreparation/505-3-.03.pdf",
        False, "505-3-.03 Foundations of Reading, Literacy, and Language"),
    "hawaii": ("https://hawaiiteacherstandardsboard.org/content/wp-content/uploads/HTSB_Licensure_Tests_List_4_24_2020-1.pdf",
        False, "HTSB Licensure Tests"),
    "idaho": ("https://boardofed.idaho.gov/wp-content/uploads/2023/01/Idaho-Standards-for-Initial-Certification-of-Professional-School-Personnel.pdf",
        False, "Idaho Standards for Initial Certification of Professional School Personnel"),
    "illinois": ("https://www.isbe.net/Documents/Educator-Preparations-Reader-Guide.pdf",
        False, "Educator Preparation: Illinois Comprehensive Literacy Plan Reader's Guide"),
    "indiana": ("https://www.in.gov/doe/files/Science-of-Reading-Early-Childhood_Elementary_Exceptional-Needs-FINAL.pdf",
        False, "Early Literacy Preparation: Science of Reading"),
    "iowa": ("https://educate.iowa.gov/media/10854/download?inline",
        False, "Literacy Changes Lives: Iowa Literacy Competencies for Educators"),
    "kansas": ("https://www.ksde.gov/licensure/teacher-licensure/science-of-reading-licensure-requirements",
        False, "Science of Reading Licensure Requirements (web page)"),
    "kentucky": ("https://www.education.ky.gov/curriculum/standards/kyacadstand/Documents/SB_9_(2022)_Implementation_Timeline-Read_to_Succeed.pdf",
        False, "Senate Bill 9 (2022) Implementation Timeline - Read to Succeed"),
    "louisiana": ("https://doe.louisiana.gov/docs/default-source/teaching/policy-implementation-timeline.pdf?sfvrsn=107a61e1_6",
        False, "Educator Talent and Workforce Development: Policy Implementation Timeline"),
    "maine": ("https://www.maine.gov/doe/sites/maine.gov.doe/files/inline-files/State%20Board%20-%20Chapter%20115%20Part%202%20Amended%20-%205.14.2025.pdf",
        False, "Chapter 115 Part II (amended 5/14/2025)"),
    "maryland": ("https://marylandpublicschools.org/stateboard/Documents/2023/0124/COMAR13A.12and13A.07.06.pdf",
        True, "COMAR 13A.12 and 13A.07.06 (reading instruction proficiency)"),
    "massachusetts": ("https://www.doe.mass.edu/edprep/resources/early-literacy-criteria.pdf",
        False, "Early Literacy Program Approval Criteria (May 2024)"),
    "michigan": ("https://www.michigan.gov/-/media/Project/Websites/mde/educator_services/rules/teacher_cert_code.pdf",
        False, "Teacher Certification Code"),
    "minnesota": ("https://mn.gov/pelsb/assets/Reading%20Requirement%20for%20Licensure%20Renewal%20-%20Recommendation%20to%20Rescind_tcm1113-419469.pdf",
        False, "Reading Requirement for Licensure Renewal"),
    "mississippi": ("https://www.mdek12.org/wp-content/uploads/sites/17/2026/11/Guidelines_for_Mississippi_Educator_Licensure_K-12_November_2026.pdf",
        False, "Guidelines for Mississippi Educator Licensure K-12 (November 2026)"),
    "missouri": ("https://dese.mo.gov/educator-quality/upcoming-praxis-changes",
        False, "Upcoming Praxis Changes (web page)"),
    "montana": ("https://opi.mt.gov/Portals/182/Page%20Files/Licensure/Ch57_from%20BPE-Agenda-Packet-March-FINAL.pdf",
        False, "Chapter 57 Educator Licensure (MAR Notice 10-57-289)"),
    "nebraska": ("https://www.education.ne.gov/wp-content/uploads/2025/09/Legislative-copy-Rule-20-9-5-25.pdf",
        False, "Title 92 Chapter 20: Approval of Educator Preparation Programs"),
    "nevada": ("https://webapp-strapi-paas-prod-nde-001.azurewebsites.net/uploads/Elementary_Education_Effective_07_28_2024_ae00a9920a.pdf",
        False, "Elementary Education (effective 7/28/2024)"),
    "new-hampshire": ("https://www.education.nh.gov/sites/g/files/ehbemt326/files/inline-documents/sonh/public-mtg-materials-sboe-6-12-2025.pdf",
        True, "State Board of Education meeting materials 6/12/2025"),
    "new-jersey": ("https://www.nj.gov/education/certification/teachers/endorsementsinstr/pdf/1001.pdf",
        False, "Teacher of Elementary School K-6 Certificate"),
    "new-mexico": ("https://web.ped.nm.gov/bureaus/licensure/licensure-requirements/elementary-license-k-8/",
        True, "Elementary License (K-8) (web page)"),
    "new-york": ("https://www.nysed.gov/sites/default/files/programs/teacher-leader-development/framework-for-integrating-the-science-of-reading-in-educator-preparation-programs-march-2025.pdf",
        True, "Framework for Integrating the Science of Reading in Educator Preparation Programs (March 2025)"),
    "north-carolina": ("https://www.dpi.nc.gov/documents/sbe/licensure-rule-revisions-compiled-final/open",
        False, "Licensure Rule Revisions"),
    "north-dakota": ("https://www.nd.gov/espb/sites/www/files/documents/Final-Reading-Standards-Adoption.pdf",
        False, "Knowledge and Practice Standards for Teachers of Reading"),
    "ohio": ("https://education.ohio.gov/getattachment/Topics/Learning-in-Ohio/Literacy/Read-Ohio/Reading-Competencies/Reading-Competencies-REVISED-2024-Accessible-Copy.pdf.aspx?lang=en-US",
        False, "Reading Competencies for All Reading Credentials and Training (July 2024)"),
    "oklahoma": ("https://oklahoma.gov/oeqa/about-oeqa/newsroom/2025/2025-06-changes_coming_to_certification_assessment_requirements_for_early_childhood_elementary_and_special_education.html",
        False, "Changes Coming to Certification Assessment Requirements (web page)"),
    "oregon": ("https://www.oregon.gov/tspc/LIC/Documents/Test%20Guide%20Table_9.2026.pdf",
        False, "Testing for Teaching License Endorsements (Sept 2026)"),
    "pennsylvania": ("https://www.pa.gov/content/dam/copapwp-pagov/en/stateboard/documents/structured%20literacy%20competencies%20program%20framework%20guidelines.pdf",
        False, "Structured Literacy Program Framework Guidelines"),
    "rhode-island": ("https://ride.ri.gov/sites/g/files/xkgbur806/files/Portals/0/Uploads/Documents/Teachers-and-Administrators-Excellent-Educators/Educator-Certification/PrepRI/EPP_R2RAct_Guidelines.pdf",
        False, "Right to Read Act Guidelines for Educator Preparation Providers"),
    "south-carolina": ("https://ed.sc.gov/educators/certification/r2s/",
        False, "R2S Endorsements (web page)"),
    "south-dakota": ("https://doe.sd.gov/certification/documents/SDTests.pdf",
        False, "Approved South Dakota State-Designated Pedagogy and Content Tests"),
    "tennessee": ("https://www.tn.gov/content/dam/tn/education/licensure/Licensure_Assessments_Guidance.pdf",
        True, "Licensure Assessments Guidance"),
    "texas": ("https://tea.texas.gov/educators/certification/educator-testing/required-and-replacement-test-chart-2.pdf",
        True, "Required Test Chart for Texas Certification"),
    "utah": ("https://schools.utah.gov/licensing/licensingfiles/UFORA%20Assessment%20Options.pdf",
        False, "UFORA Assessment Options"),
    "vermont": ("https://education.vermont.gov/sites/aoe/files/documents/edu-vermont-testing-requirements-for-educator-licensure.pdf",
        False, "Vermont Testing Requirements for Educator Licensure"),
    "virginia": ("https://www.doe.virginia.gov/teaching-learning-assessment/teaching-in-virginia/teacher-licensure/index-of-required-teacher-training",
        True, "Index of Required Teacher Training (web page)"),
    "washington": ("https://www.pesb.wa.gov/preparation-programs/standards/endorsement-competencies/elementary-education/",
        False, "Elementary Education Competencies 2014 (web page)"),
    "west-virginia": ("https://wvde.us/media/8381/attachment-e-081325pdf",
        False, "West Virginia Licensure Testing Directory (August 2025)"),
    "wisconsin": ("https://dpi.wi.gov/sites/default/files/imce/licensing/pdf/Out_of_State_Testing_Guidance.pdf",
        False, "Out-of-State Testing Requirements for Wisconsin Licensure (March 2026)"),
    "wyoming": ("https://wyomingptsb.com/wp-content/uploads/misc/10-22-2025-PTSB-Rule-Changes-Chps%203,%204,%20&%205-Public-Notice-Packet.pdf",
        False, "PTSB Rule Changes Chapters 3, 4, 5 (public notice, Oct 2025)"),
}


def main() -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    have = {r["state"] for r in read_manifest() if r["corpus"] == CORPUS}
    for n, (slug, (url, archive, title)) in enumerate(DOCUMENTS.items(), start=1):
        name = slug.replace("-", " ").title()
        if name in have:
            continue
        found = [p for p in FOLDER.glob(f"{slug}.*")]
        if found:
            path = found[0]
        else:
            got = _fetch({"source_url": url, "archive": archive}, pages=True)
            if isinstance(got, str):
                print(f"{name}: {got}")
                continue
            path = FOLDER / f"{slug}.{got[2]}"
            path.write_bytes(got[1])
        content = path.read_bytes()
        add_to_manifest({"doc_id": f"{PREFIX}-{n:03d}", "title": title, "corpus": CORPUS, "date": "",
                         "source_url": url, "state": name, "search_group": "certification",
                         "file": str(path.relative_to(ROOT)), "sha256": sha256_bytes(content)})
        print(f"{PREFIX}-{n:03d} {name}: {title}")


if __name__ == "__main__":
    main()
