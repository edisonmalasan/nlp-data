# Routing-scope candidates not represented in collection — PROPOSAL ONLY

**Status:** 2026-11-27, **not approved, not implemented in the routing engine.** GOAL §5
allows supporting agencies outside the collection *if permitted by the approved routing
scope*. That scope is still open (D-12). This document records plausible candidates so the
decision has something concrete to rule on; none of these agencies can be assigned by
`src/annotate/routing.py` today.

## Why this list exists

`data/provenance/government_agencies.csv` contains 47 agencies that published the
collected posts. A comment may concern an agency that never published the post. If the
approved routing scope includes such bodies, the mandate registry must be extended with
**checked official sources**, not guessed IDs or URLs.

## Candidate agencies (no official source checked yet)

| Candidate body | Concern it could cover | Evidence in the corpus |
|---|---|---|
| CHED | Tertiary / college concerns | Comments about "college", "university" and scholarships on DepEd posts |
| DOLE | Employment, labor standards, overseas employment | Wage, job and OFW comments on DTI/DA posts |
| BOC | Customs duties and importation | Importation complaints on DA posts |
| SEC | Securities market / investment | Stock-market comments on BSP/PAGCOR-adjacent posts |
| DAR | Agrarian reform and land | Land-related remarks on DA posts |
| DOT | Tourism promotion | Museum/heritage and travel comments |
| NCCA / National Historical Commission | Arts, culture, historical properties | Museum and heritage requests |
| TESDA | Technical-vocational training | Skills-training remarks on education posts |
| DENR–EMB | Pollution enforcement (specific bureau) | "illegal discharge into the river" type comments |
| NEA / electric cooperatives | Electricity supply | Power-outage comments on DPWH/PAGASA posts |
| MWSS / water districts | Water supply and sewerage | Water-supply requests on DPWH/DOH posts |
| DICT / NTC | Internet, telecoms and digital services | Website/app/connectivity complaints |
| LGU (barangay / city / province) | Local roads, local drainage, local permits | Many "sa amin / barangay" requests — currently `outside_scope`, never invented as a named LGU |

Each of these would need: a canonical ID, official name, checked mandate URL and section,
jurisdiction, exclusions, access date and `review_status = web_verified` before it could
receive an assignment. Until then they are `needs_official_source` in principle and
**no routing row names them**.

## Rules that continue to apply

- Do not invent a specific LGU from an unspecified locality. An unknown locality stays
  `outside_scope` / `ambiguous`.
- Do not infer responsibility from a source page, an agency mention or a keyword.
- Do not add a candidate to the assignable set to make a multiclass target easier.
- Existing `assigned` rows remain limited to the 17 `web_verified` mandates.

## Decision needed

Adviser + RRL owner: rule on D-12 (taxonomy and mandate subset) and D-13 (LGU outcome).
If approved, regenerate `agency_mandates.csv` via `tools/build_mandate_registry.py` with
checked sources for any added body, rerun `src/annotate/routing.py`, and rebuild the
package. No such change has been made in this revision.
