"""
build_mandate_registry.py — generate data/provenance/agency_mandates.csv.

A *routing* registry, deliberately separate from the source registry
(government_agencies.csv). Being the agency whose page published a post is NOT
evidence of legal responsibility for the action requested in a comment.

Provenance rule: a row gets review_status = `web_verified` only when its source
was fetched and read during this revision (access date below). Agencies without
a checked official source are emitted with `needs_official_source`, an EMPTY
source_url, and NO routing weight. The routing engine never assigns an agency
from a row that is not `web_verified`.

Sources checked (HTTP 200, Lawphil Project / Arellano Law Foundation):
  EO 124 (1987)  DPWH reorganisation and powers
  RA 11310 (2019) 4Ps Act — DSWD is the lead agency (Sec. 14)
  RA 9155 (2001) Governance of Basic Education Act — DepEd (Sec. 6-7)
  RA 7160 (1991) Local Government Code — local-road jurisdiction / DILG relation
  RA 9514 (2008) Fire Code of the Philippines — BFP
  RA 10121 (2010) Philippine Disaster Risk Reduction and Management Act — NDRRMC
  RA 7394 (1992) Consumer Act of the Philippines — DTI
  RA 8435 (1997) Agriculture and Fisheries Modernization Act — DA
  RA 10606 (2013) National Health Insurance Act — PhilHealth
  RA 8424 (1997) National Internal Revenue Code — BIR
  RA 8981 (2000) PRC Modernization Act — PRC
  RA 9711 (2009) Food and Drug Administration Act — FDA
  RA 7678 (1994) PHIVOLCS strengthening — PHIVOLCS
  RA 8492 (1998) National Museum System — NMP
  RA 7653 (1993) New Central Bank Act — BSP
  RA 6847 (1990) PAGCOR charter
  RA 11332 (2019) Mandatory Reporting of Notifiable Diseases — narrow DOH scope

Usage: python tools/build_mandate_registry.py
"""

from __future__ import annotations

import csv
import io
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY = os.path.join(ROOT, "data", "provenance", "government_agencies.csv")
OUT = os.path.join(ROOT, "data", "provenance", "agency_mandates.csv")

ACCESS_DATE = "2026-11-27"
VERIFY_METHOD = "web_fetch_lawphil_2026-11-27"

FIELDS = [
    "mandate_id", "agency_id", "agency_name", "agency_abbr", "parent_body",
    "issue_categories", "responsibility", "jurisdiction", "exclusions_overlaps",
    "source_title", "source_url", "source_section", "access_date",
    "verification_method", "review_status", "notes",
]

LP = "https://lawphil.net/"

# agency_id -> list of mandate records. Only checked sources appear here.
VERIFIED = {
    "dpwh": [{
        "categories": "roads_bridges;water_drainage_flood",
        "responsibility": "National public works: construction, repair and maintenance of national roads, bridges and flood-control/drainage infrastructure",
        "jurisdiction": "National roads and bridges; national flood-control works",
        "exclusions": "Barangay/municipal/city roads and local drainage are LGU responsibilities under RA 7160; an unspecified 'road here' is not automatically national",
        "title": "Executive Order No. 124 (1987), Reorganizing the Ministry of Public Works and Highways",
        "url": LP + "executive/execord/eo1987/eo_124_1987.html",
        "section": "EO 124, powers and functions",
        "notes": "Do not assign every road/bridge request to DPWH. Require a national-road signal and no local-only signal.",
    }],
    "dswd": [{
        "categories": "social_welfare",
        "responsibility": "Lead agency for the Pantawid Pamilyang Pilipino Program (4Ps): targeting, cash grants, grievance redress",
        "jurisdiction": "National 4Ps programme; DSWD is central planning, coordinating, implementing and monitoring body",
        "exclusions": "Only 4Ps is verified here. Other ayuda/livelihood programmes need a separate checked mandate before assignment.",
        "title": "Republic Act No. 11310 (2019), 4Ps Act",
        "url": LP + "statutes/repacts/ra2019/ra_11310_2019.html",
        "section": "Sec. 14 (Lead Agency); Sec. 15(d) (grievance redress)",
        "notes": "Assign only when the comment names 4Ps/Pantawid or a clearly DSWD-administered cash grant.",
    }],
    "deped": [{
        "categories": "basic_education",
        "responsibility": "Authority, accountability and responsibility for access, equity and quality of basic education; schools, teachers, curriculum and learning resources",
        "jurisdiction": "Public and private basic education (elementary and secondary), nationwide",
        "exclusions": "Tertiary/college concerns (CHED) and technical-vocational concerns (TESDA) are outside this verified mandate; school-level facilities may involve LGUs",
        "title": "Republic Act No. 9155 (2001), Governance of Basic Education Act",
        "url": LP + "statutes/repacts/ra2001/ra_9155_2001.html",
        "section": "Sec. 6-7 (Governance; powers, duties and functions)",
        "notes": "A request about classrooms, teachers or school support in basic education is supported.",
    }],
    "dilg": [{
        "categories": "local_government",
        "responsibility": "National supervision and coordination of local government units; local government administration",
        "jurisdiction": "Oversight of LGUs, not direct provision of local roads, water or fire services",
        "exclusions": "A request for a local repair is an LGU service matter, not automatically a DILG service request",
        "title": "Republic Act No. 7160 (1991), Local Government Code of 1991",
        "url": LP + "statutes/repacts/ra1991/ra_7160_1991.html",
        "section": "Local government powers and responsibilities (general)",
        "notes": "Use to classify LGU jurisdiction as outside national routing scope, not as a catch-all assignee.",
    }],
    "bfp": [{
        "categories": "fire_emergency",
        "responsibility": "Fire prevention, fire suppression and enforcement of the Fire Code",
        "jurisdiction": "Nationwide fire protection and fire-safety regulation",
        "exclusions": "General disaster coordination belongs to NDRRMC/OCD; medical emergencies are outside",
        "title": "Republic Act No. 9514 (2008), Fire Code of the Philippines",
        "url": LP + "statutes/repacts/ra2008/ra_9514_2008.html",
        "section": "Fire Code, general provisions",
        "notes": "Fire trucks, hydrants, fire safety and fire prevention are supported.",
    }],
    "ndrrmc": [{
        "categories": "disaster_management",
        "responsibility": "National disaster risk reduction and management: coordination, preparedness, response and rehabilitation",
        "jurisdiction": "National DRRM system; aggregates LGU and agency disaster action",
        "exclusions": "A single local rescue or a routine road repair is not a national DRRM request",
        "title": "Republic Act No. 10121 (2010), Philippine Disaster Risk Reduction and Management Act",
        "url": LP + "statutes/repacts/ra2010/ra_10121_2010.html",
        "section": "DRRM system and council mandate",
        "notes": "Assign only for explicitly disaster/flood/calamity coordination requests.",
    }],
    "dti": [{
        "categories": "consumer_trade",
        "responsibility": "Consumer protection and fair trade; trade and industry regulation",
        "jurisdiction": "Consumer complaints, trade practices, business-name concerns",
        "exclusions": "Product safety/health claims may belong to FDA; local business permits are LGU matters",
        "title": "Republic Act No. 7394 (1992), Consumer Act of the Philippines",
        "url": LP + "statutes/repacts/ra1992/ra_7394_1992.html",
        "section": "Declaration of policy and consumer protection provisions",
        "notes": "Online seller complaints and consumer protection are supported.",
    }],
    "dacentralphilippines": [{
        "categories": "agriculture_livelihood",
        "responsibility": "Agriculture and fisheries modernization, production support, market and livelihood programmes",
        "jurisdiction": "National agriculture and fisheries sector",
        "exclusions": "Land-use conversion and agrarian reform are under other agencies; LGU extension services are local",
        "title": "Republic Act No. 8435 (1997), Agriculture and Fisheries Modernization Act",
        "url": LP + "statutes/repacts/ra1997/ra_8435_1997.html",
        "section": "Declaration of policy and modernization programs",
        "notes": "Requests for farm support, seeds, hog/livestock industry measures are supported.",
    }],
    "PhilHealthofficial": [{
        "categories": "health_insurance",
        "responsibility": "National health insurance programme: membership, premiums, benefits and claims",
        "jurisdiction": "National Health Insurance Program, nationwide",
        "exclusions": "Clinical quality and service delivery are DOH/LGU concerns; medicine regulation is FDA",
        "title": "Republic Act No. 10606 (2013), National Health Insurance Act",
        "url": LP + "statutes/repacts/ra2013/ra_10606_2013.html",
        "section": "NHIP membership and benefits provisions",
        "notes": "Member registration, premium, benefit and claims requests are supported.",
    }],
    "birgovph": [{
        "categories": "tax_revenue",
        "responsibility": "Assessment and collection of national internal revenue taxes",
        "jurisdiction": "National tax administration",
        "exclusions": "Local business taxes are LGU revenue; customs duties are under BOC",
        "title": "Republic Act No. 8424 (1997), National Internal Revenue Code",
        "url": LP + "statutes/repacts/ra1997/ra_8424_1997.html",
        "section": "National Internal Revenue Code, general provisions",
        "notes": "Filing deadlines, tax forms and internal-revenue concerns are supported.",
    }],
    "professionalregulationcommission": [{
        "categories": "professional_licensure",
        "responsibility": "Regulation of professions: licensure examination, registration and license renewal",
        "jurisdiction": "Nationwide professional regulation",
        "exclusions": "Employment disputes belong to DOLE; academic degree concerns belong to schools/CHED",
        "title": "Republic Act No. 8981 (2000), PRC Modernization Act",
        "url": LP + "statutes/repacts/ra2000/ra_8981_2000.html",
        "section": "PRC powers and functions",
        "notes": "PRC ID, renewal and examination requests are supported.",
    }],
    "fdagovph": [{
        "categories": "food_drug_safety",
        "responsibility": "Regulation of food, drugs, devices and cosmetics: safety, quality and approval",
        "jurisdiction": "Nationwide food and drug regulation",
        "exclusions": "Clinical treatment decisions and hospital services are outside FDA's mandate",
        "title": "Republic Act No. 9711 (2009), Food and Drug Administration Act",
        "url": LP + "statutes/repacts/ra2009/ra_9711_2009.html",
        "section": "FDA powers and functions",
        "notes": "Requests to test/inspect food or drug products are supported.",
    }],
    "PHIVOLCS": [{
        "categories": "geohazard_monitoring",
        "responsibility": "Earthquake and volcano monitoring, hazard information and warning",
        "jurisdiction": "Nationwide seismology and volcanology",
        "exclusions": "Weather and typhoon forecasting belong to PAGASA; engineering works belong to DPWH",
        "title": "Republic Act No. 7678 (1994), Strengthening PHIVOLCS",
        "url": LP + "statutes/repacts/ra1994/ra_7678_1994.html",
        "section": "PHIVOLCS mandate and functions",
        "notes": "Do not assign a generic weather request to PHIVOLCS.",
    }],
    "nationalmuseumofthephilippines": [{
        "categories": "culture_museum",
        "responsibility": "National Museum system: museums, collections, exhibitions and cultural resources",
        "jurisdiction": "National museums and cultural properties under the National Museum",
        "exclusions": "General arts policy belongs to NCCA; tourism promotion to DOT",
        "title": "Republic Act No. 8492 (1998), National Museum System Act",
        "url": LP + "statutes/repacts/ra1998/ra_8492_1998.html",
        "section": "Establishment of the National Museum System",
        "notes": "Requests about museum opening hours, exhibits and collections are supported.",
    }],
    "BangkoSentralngPilipinas": [{
        "categories": "central_banking",
        "responsibility": "Central banking, monetary policy, banking supervision and currency",
        "jurisdiction": "National banking system",
        "exclusions": "Deposit insurance is PDIC; securities market regulation is SEC",
        "title": "Republic Act No. 7653 (1993), New Central Bank Act",
        "url": LP + "statutes/repacts/ra1993/ra_7653_1993.html",
        "section": "BSP objectives and functions",
        "notes": "Banking/circular access and currency concerns are supported.",
    }],
    "pagcor.ph": [{
        "categories": "gaming",
        "responsibility": "Regulation and operation of gaming and casino activities",
        "jurisdiction": "Gaming industry, nationwide",
        "exclusions": "Illegal gambling enforcement may involve police; lottery/charity gaming is PCSO",
        "title": "Republic Act No. 6847 (1990), PAGCOR charter",
        "url": LP + "statutes/repacts/ra1990/ra_6847_1990.html",
        "section": "PAGCOR powers and functions",
        "notes": "Gaming-site complaints are supported; a generic consumer complaint is not.",
    }],
    "doh": [{
        "categories": "notifiable_disease_reporting",
        "responsibility": "Public health service standards and mandatory reporting of notifiable diseases",
        "jurisdiction": "Nationwide public health and disease surveillance",
        "exclusions": "This is a NARROW verified scope (notifiable diseases). Health insurance belongs to PhilHealth; local health facilities to LGUs",
        "title": "Republic Act No. 11332 (2019), Mandatory Reporting of Notifiable Diseases Act",
        "url": LP + "statutes/repacts/ra2019/ra_11332_2019.html",
        "section": "Notifiable disease reporting and health authority functions",
        "notes": "Narrow category: only notifiable-disease reporting/surveillance requests. General health-service requests stay unknown on this source.",
    }],
}


def main() -> int:
    agencies = {}
    with io.open(REGISTRY, encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            aid = (r.get("agency_id") or "").strip()
            if aid and aid not in agencies:
                agencies[aid] = (r.get("agency_name", ""), r.get("parent_department", ""),
                                 r.get("agency_abbr", ""))

    out = []
    for aid in sorted(agencies):
        name, parent, abbr = agencies[aid]
        records = VERIFIED.get(aid)
        if records:
            for i, rec in enumerate(records, 1):
                out.append({
                    "mandate_id": f"M-{aid}-{i:02d}",
                    "agency_id": aid, "agency_name": name, "agency_abbr": abbr,
                    "parent_body": parent,
                    "issue_categories": rec["categories"],
                    "responsibility": rec["responsibility"],
                    "jurisdiction": rec["jurisdiction"],
                    "exclusions_overlaps": rec["exclusions"],
                    "source_title": rec["title"], "source_url": rec["url"],
                    "source_section": rec["section"], "access_date": ACCESS_DATE,
                    "verification_method": VERIFY_METHOD,
                    "review_status": "web_verified", "notes": rec["notes"],
                })
        else:
            out.append({
                "mandate_id": f"M-{aid}-00",
                "agency_id": aid, "agency_name": name, "agency_abbr": abbr,
                "parent_body": parent, "issue_categories": "",
                "responsibility": "", "jurisdiction": "", "exclusions_overlaps": "",
                "source_title": "", "source_url": "", "source_section": "",
                "access_date": "", "verification_method": "",
                "review_status": "needs_official_source",
                "notes": "No official mandate document checked in this revision. Not eligible for routing assignment.",
            })

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with io.open(OUT, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(out)

    n_ver = sum(1 for r in out if r["review_status"] == "web_verified")
    print(f"wrote {OUT}: {len(out)} mandate rows, {n_ver} web_verified, "
          f"{len(out) - n_ver} needs_official_source")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
