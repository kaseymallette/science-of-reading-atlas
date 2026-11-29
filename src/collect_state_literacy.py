"""State literacy corpus: one literacy plan or literacy guidance document per state from the
state department of education (README 2.4), chosen by hand. Where a state publishes no
document, its web page is used. Not screened.

Usage:
    uv run src/collect_state_literacy.py   # download any missing file and add all 50 to the manifest
"""

from __future__ import annotations

import shutil

from atlas.common import RAW_DIR, ROOT, add_to_manifest, read_manifest, sha256_bytes
from collect_agencies import _fetch

CORPUS = "state_literacy"
PREFIX = "LIT"
FOLDER = RAW_DIR / "state_literacy"
# Sites that block automated access (robots.txt); these PDFs were saved by hand.
MANUAL = {
    "minnesota": ROOT / "data" / "manual" / "agencies" / "idcplg.pdf",
    "indiana": ROOT / "data" / "manual" / "77240.pdf",
    "north-carolina": ROOT / "data" / "manual" / "FINAL_ 2026-2027 CPRA.pdf",
}

# slug -> (url, read from the Internet Archive copy, title)
DOCUMENTS = {
    "alabama": ("https://www.alabamaachieves.org/wp-content/uploads/2023/11/CAS-2020-Alabama-Literacy-Act-Implementation-Guide.pdf", False, "Alabama Literacy Act Implementation Guide"),
    "alaska": ("https://education.alaska.gov/akreads/Alaska%20Literacy%20Blueprint.ac.1.pdf", False, "Alaska Literacy Blueprint"),
    "arizona": ("https://www.azed.gov/sites/default/files/2024/10/AZ%20State%20Literacy%20Instruction%20Plan_2024%201.pdf", True, "Arizona State Literacy Instruction Plan (2024)"),
    "arkansas": ("https://dese.ade.arkansas.gov/Files/20210430125235_2021%20Literacy%20Plan%20Improvement%20and%20Requirement.pdf", True, "Arkansas District Literacy Plan Improvement and Requirements (2021)"),
    "california": ("https://www.cde.ca.gov/ci/pl/documents/cacompstatelitplan.pdf", True, "California Comprehensive State Literacy Plan"),
    "colorado": ("https://ed.cde.state.co.us/coloradoliteracy", False, "Colorado Literacy"),
    "connecticut": ("https://portal.ct.gov/-/media/SDE/Academic-Office/CLRRS/K-3LiteracyStrategy.pdf", False, "Connecticut's K-3 Literacy Strategy"),
    "delaware": ("https://education.delaware.gov/wp-content/uploads/2026/03/2025-2028_DDOE_literacy_plan_accessible.pdf", True, "Delaware Early Literacy Plan 2025-2028"),
    "florida": ("https://www.fldoe.org/core/fileparse.php/7506/urlt/1123-LitPolIniImpLotAch.pdf", True, "Florida Literacy Policy and Initiatives"),
    "georgia": ("https://apps.gadoe.org/sboe/SBOE%20Rules/160-4-2-.40.pdf", False, "Georgia Unified Literacy Plan (SBOE Rule 160-4-2-.40)"),
    "hawaii": ("https://www.hawaiipublicschools.org/DOE%20Forms/OCID-CLSD-FINAL.pdf", False, "Hawaii Comprehensive Literacy State Development Plan"),
    "idaho": ("https://www.sde.idaho.gov/wp-content/uploads/2026/09/2026-Idaho-Comprehensive-Literacy-Plan.pdf", False, "2026 Idaho Comprehensive Literacy Plan"),
    "illinois": ("https://www.isbe.net/Documents/IL-Comp-Literacy-Plan-2024.pdf", False, "Illinois Comprehensive Literacy Plan (2024)"),
    "indiana": ("https://www.applitrack.com/elkhartin/onlineapp/1BrowseFile.aspx?id=50116", False, "Indiana's Priorities for Early Literacy"),
    "iowa": ("https://educate.iowa.gov/media/11389/download?inline=", False, "Iowa Comprehensive State Literacy Plan Brief 2024-2032"),
    "kansas": ("https://www.ksde.gov/docs/default-source/csas/kansas-education-framework-for-literacy.pdf?Status=Master&sfvrsn=9f6fbbd8_4", False, "Kansas Education Framework for Literacy"),
    "kentucky": ("https://www.education.ky.gov/curriculum/EarlyLiteracy/Documents/Fulfilling_KyMTSS_Vision_of_Equitable_Literacy_Access.pdf", False, "Fulfilling the KyMTSS Vision of Equitable Literacy Access"),
    "louisiana": ("https://doe.louisiana.gov/docs/default-source/literacy/louisiana-comprehensive-literacy-plan.pdf?sfvrsn=500c6418_2", False, "Louisiana Comprehensive Literacy Plan"),
    "maine": ("https://www.maine.gov/doe/sites/maine.gov.doe/files/inline-files/Literacy%20-%20Maine%20State%20Literacy%20Action%20Plan%20-%2010.8.2025.pdf", False, "Maine State Literacy Action Plan (2025)"),
    "maryland": ("https://www.marylandpublicschools.org/stateboard/Documents/2026/0623/Comprehensive-Literacy-Policy-A.pdf", True, "Maryland Comprehensive Literacy Policy"),
    "massachusetts": ("https://www.doe.mass.edu/instruction/screening-guide.pdf", False, "Massachusetts Early Literacy Screening Guidance"),
    "michigan": ("https://www.michigan.gov/mde/-/media/Project/Websites/mde/Literacy/Professional-Learning/PDF/Science-of-Reading-Professional-Learning-Statewide-Implementation-Plan.pdf", False, "Michigan Science of Reading Professional Learning Statewide Implementation Plan"),
    "minnesota": ("https://education.mn.gov/mdeprod/idcplg?IdcService=GET_FILE&dDocName=prod082303&RevisionSelectionMethod=latestReleased&Rendition=primary", False, "Minnesota READ Act K-3 Screening Tool Review Criteria"),
    "mississippi": ("https://www.mdek12.org/sites/default/files/mclp-7-16-2017_final-(1).pdf", False, "Mississippi Comprehensive Literacy Plan"),
    "missouri": ("https://dese.mo.gov/media/pdf/comprehensive-literacy", False, "Missouri Comprehensive Literacy Guidance"),
    "montana": ("https://opi.mt.gov/Portals/182/MTOPI_ProjectNarrative%20-%20Coverpage.pdf?ver=2024-11-12-152858-007", False, "Montana Comprehensive Literacy Project Narrative"),
    "nebraska": ("https://education.ne.gov/wp-content/uploads/2025/02/File_-Nebraska-Literacy-Project-Plan-and-Overview_1.30.25.pdf", False, "Nebraska Literacy Project Plan and Overview"),
    "nevada": ("https://doe.nv.gov/news-media/2025-press-releases/nevada-department-of-education-announces-release-of-revised-state-literacy-plan", False, "Nevada Department of Education Announces Release of Revised State Literacy Plan"),
    "new-hampshire": ("https://www.education.nh.gov/sites/g/files/ehbemt326/files/inline-documents/sonh/technical-advisory-hb-1015-literacy.pdf", True, "New Hampshire Technical Advisory: HB 1015 Literacy"),
    "new-jersey": ("https://www.nj.gov/education/lear/documents/NJ_Literacy_Framework.pdf", False, "New Jersey Literacy Framework"),
    "new-mexico": ("https://web.ped.nm.gov/wp-content/uploads/2026/02/New-Mexico-Statewide-Literacy-Framework-2026.pdf", True, "New Mexico Statewide Literacy Framework (2026)"),
    "new-york": ("https://www.nysed.gov/sites/default/files/programs/standards-instruction/literacy-brief-1.pdf", True, "New York State Literacy Initiative: Science of Reading: What Is It? (Brief 1 of 7)"),
    "north-carolina": ("https://drive.google.com/file/d/15oxtqPDxURyCjfUMy9NVoBH3oSrfFd3c/view", False, "North Carolina 2026-27 Comprehensive Plan for Reading Achievement"),
    "north-dakota": ("https://www.nd.gov/dpi/sites/www/files/documents/Academic%20Support/ND%20Narrative%20Final_6.20.2024.pdf", False, "North Dakota Comprehensive Literacy State Development Application Narrative"),
    "ohio": ("https://education.ohio.gov/getattachment/Topics/Learning-in-Ohio/Literacy/Ohios-Plan-to-Raise-Literacy-Achievement.pdf", False, "Ohio's Plan to Raise Literacy Achievement"),
    "oklahoma": ("https://oklahoma.gov/content/dam/ok/en/osde/documents/services/literacy-policy-and-programs/2024%20Literacy%20for%20All%20Comprehensive%20Literacy%20Plan%20FINAL.pdf", False, "Oklahoma Literacy for All Comprehensive Literacy Plan (2024)"),
    "oregon": ("https://www.oregon.gov/ode/educator-resources/standards/ELA/Documents/Literacy%20Framework_2023.pdf", False, "Oregon's Early Literacy Framework (2023)"),
    "pennsylvania": ("https://www.pa.gov/content/dam/copapwp-pagov/en/education/documents/instruction/curriculum/ela/paslp/paslp%20final.pdf", False, "Pennsylvania State Literacy Plan"),
    "rhode-island": ("https://ride.ri.gov/sites/g/files/xkgbur806/files/Portals/0/Uploads/Documents/Instruction-and-Assessment-World-Class-Standards/Literacy/RICLP/RICLG-5.23.17.pdf", False, "Rhode Island Comprehensive Literacy Guidance"),
    "south-carolina": ("https://ed.sc.gov/instruction/early-learning-and-literacy/read-to-succeed/reading-plans-state-district-and-school/2024-2025-sc-state-reading-plan", False, "South Carolina State Reading Plan 2024-2025"),
    "south-dakota": ("https://doe.sd.gov/literacy/documents/LiteracyFramework-083023.pdf", False, "South Dakota Literacy Framework"),
    "tennessee": ("https://www.tn.gov/content/dam/tn/education/learning-acceleration/AC_EL_TNCommitmentToEarlyLiteracy-Updated.pdf", True, "Tennessee's Commitment to Early Literacy"),
    "texas": ("https://tea.texas.gov/curriculum-and-instruction/instructional-materials/2025-texas-state-literacy-plan.pdf", False, "2025 Texas State Literacy Plan"),
    "utah": ("https://www.schools.utah.gov/curr/englishlanguagearts/_elaresources_/_Utah%20Early%20Literacy%20Handbook.pdf", False, "Utah Early Literacy Handbook"),
    "vermont": ("https://education.vermont.gov/sites/aoe/files/documents/edu-review-and-recommendations-universal-reading-screeners-2025.pdf", False, "Vermont Review and Recommendations for Universal Reading Screeners (2025)"),
    "virginia": ("https://www.doe.virginia.gov/home/showpublisheddocument/53149/638454927013200000", True, "Virginia Literacy Updates"),
    "washington": ("https://ospi.k12.wa.us/sites/default/files/2026-05/2026-wa-state-literacy-framework.pdf", False, "Washington State Literacy Framework K-6 (2026)"),
    "west-virginia": ("https://wvde.us/media/1628/policy-brief-science-reading-1-accpdf", False, "West Virginia Policy Brief: Science of Reading"),
    "wisconsin": ("https://dpi.wi.gov/sites/default/files/imce/wi-reads/pdf/Early_Literacy_Remediation_Plan_Toolkit.pdf", False, "Wisconsin Act 20 Early Literacy Remediation Plan Toolkit"),
    "wyoming": ("https://edu.wyoming.gov/wp-content/uploads/2023/10/2024-Wyoming-K-3-Literacy-Guidance-Framework.pdf", False, "Wyoming K-3 Literacy Guidance Framework (2024)"),
}


def main() -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    have = {r["state"] for r in read_manifest() if r["corpus"] == CORPUS}
    for n, (slug, (url, archive, title)) in enumerate(DOCUMENTS.items(), start=1):
        name = slug.replace("-", " ").title()
        if name in have:
            continue
        found = list(FOLDER.glob(f"{slug}.*"))
        if found:
            path = found[0]
        elif slug in MANUAL:
            path = FOLDER / f"{slug}.pdf"
            shutil.copyfile(MANUAL[slug], path)
        else:
            got = _fetch({"source_url": url, "archive": archive}, pages=True)
            if isinstance(got, str):
                print(f"{name}: {got}")
                continue
            path = FOLDER / f"{slug}.{got[2]}"
            path.write_bytes(got[1])
        add_to_manifest({"doc_id": f"{PREFIX}-{n:03d}", "title": title, "corpus": CORPUS, "date": "",
                         "source_url": url, "state": name, "search_group": "state_literacy",
                         "file": str(path.relative_to(ROOT)), "sha256": sha256_bytes(path.read_bytes())})
        print(f"{PREFIX}-{n:03d} {name}: {title}", flush=True)


if __name__ == "__main__":
    main()
