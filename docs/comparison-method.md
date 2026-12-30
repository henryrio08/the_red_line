# Comparison homes: first research cohort

Defined December 23, 2026. This is an inspectable selection of physically similar recorded homes with historical sales. It supports investigating comparisons across the City of Milwaukee. It does not estimate a current value, apply price adjustments, or establish a causal amount of discrimination.

## Sources and timing

Use the already audited MPROP and selected 2024, 2025, or 2026 valid-sales snapshots described in [the property notes](property-data.md). The city's [Assessor data page](https://city.milwaukee.gov/assessor/data) links annual sales files. The [MPROP dictionary](https://city.milwaukee.gov/ImageLibrary/Public/GIS/MMDocumentation/MPROP_Documentation.pdf), Appendix A, identifies assessment class `1` as residential and `5` as condominium.

Match physical characteristics from the same MPROP snapshot for both the subject and candidate properties. Its `BLDG_AREA` and the sales file's `FinishedSqft` are different recorded measures; do not substitute them or compute an adjustment using an assumed equivalence. Show the selected sale's raw finished-area field separately. MPROP characteristics can be later than the sale, so the record cannot establish a home's condition when sold. A known construction year after the selected sale year excludes that candidate.

The CLI defaults to 2024 sales, even when those records were retrieved in 2026. The local app initially selects 2026; each report still uses one explicit year and keeps periods separate. Published 2026 coverage is partial; recorded year alone does not establish recency or suitability for a particular appraisal. The [OCC's consumer guidance](https://www.helpwithmybank.gov/help-topics/mortgages-home-equity/appraisals/appraisal-disagree.html) describes supplying factual corrections and relevant comparison properties when questioning an appraisal, and emphasizes recent relevant sales. This dataset alone cannot establish suitability for a current valuation review. No lender submission or complaint is generated.

## Explicit default rules

The tracked [rule file](../content/comparison_rules.json) records the method version and resolved settings. These are initial project choices, not a professionally calibrated appraisal standard.

- Subject: one recorded unit, residential assessment class `1`, usable positive building/lot areas, plausible construction and assessment years, positive bedrooms/full baths, and a known nonnegative half-bath count. Missing and unknown zero structural fields do not become exact matches.
- Sale candidate: a different parcel, a sale in the explicitly selected year with positive finite price, `Residential` property type, one recorded unit at sale, and not sold as vacant land. It must match exactly one current property record with the same assessment year as the subject and pass the same physical-field checks.
- Physical windows: building area within 25% of the subject, construction year within 20 years, bedrooms within one, full baths equal, half baths within one, and lot area within 50%. Bounds are inclusive. The search does not silently widen these windows when results are scarce.
- City-wide scope: no neighborhood, ZIP, historical grade, applicant/resident characteristics, or assessment amount is used to select or rank physical matches. Sale prices must be valid positive numbers, but their magnitude is not used for the physical windows or ranking. This allows inspection beyond immediate neighbors; location, condition, renovation, construction style, and amenities still require separate review.
- One displayed sale per parcel: keep its latest eligible sale in the selected year. Same-date ties use the highest source API row ID, not the price or `PropertyID`. Preserve the alternative eligible rows in the audit rather than treating them as extra independent homes.
- Ranking: smaller relative building-area difference first, then smaller year, bedroom, full-bath, half-bath, and relative lot-area differences, followed by parcel taxkey for stable ties. This is lexicographic ordering, not a learned score or dollar adjustment. Display at most six homes by default and retain the full ranked pool in the JSON audit.

The subject's own sales are always excluded. An ineligible subject, insufficient subject fields, and a valid search with no matches are distinct outcomes. Condominiums, commercial parcels, and multi-unit properties need their own future definitions rather than a residential fallback.

## What the report must expose

Show the subject's matching inputs and each candidate's recorded address, taxkey, assessment year, building/lot area, construction year, bedrooms, bathrooms, signed differences from the subject, selected sale date, and recorded price. Show the candidate's sale-era finished area separately without equating it to MPROP building area. Display the rule settings, exclusions, candidate counts, and ranking order.

The JSON export retains exact input checksums and snapshot IDs, the rule-file checksum and resolved values, every sale row's first exclusion or inclusion outcome, all eligible alternative rows, and the complete ranked candidate pool. First-failed exclusions must reconcile to the source-row total. Reordering input rows or changing sale prices alone must not change the physical ranking or chosen same-date tie.

No sale-price range is labeled as the subject's fair value. Avoid claims that omitting race or neighborhood information makes the underlying data unbiased. This first release supplies examples and exposes assumptions; evaluation of a valuation model remains separate work.

## Checked reference results

For parcel `0730430000`, the 5,690-row sales snapshot produces 777 eligible sale rows and 759 other eligible parcels. The first six have their exact prices, dates, physical differences, and full raw selected records retained. Two subject-sale rows are excluded. The first-failed outcome counts reconcile to all 5,690 source rows; first-failed matching exclusions are not a count of every possible issue in each record.

Parcel `3610133100` has commercial assessment class `2`, so the comparison state is unsupported and all 5,690 sales remain not evaluated for that subject. Its property facts and history cards remain available. The first release does not reuse the residential cohort for commercial, condominium, or multi-unit subjects.

Half-bath zero is permitted as a recorded count; the app cannot establish that every zero is a measured absence. Structural-field reliability and post-sale changes remain review limits. The default lexicographic hierarchy can rank an exact area match with a larger age difference ahead of a nearly equal area match with a smaller age difference. The rule is disclosed so this tradeoff can be examined.

The full suite has 165 tests. Real report generation and browser checks verified six displayed homes, rule/exclusion details, the first sale's source details, the unsupported commercial state, preserved history cards, and no page overflow at 390 pixels. Execution and browser checks were on the development Mac; Windows commands remain the user's local step.

## Annual extension

The original [2024 settings](../content/comparison_rules.json), [2025 settings](../content/comparison_rules_2025.json), and [2026 settings](../content/comparison_rules_2026.json) have separate IDs with the same physical rules. `--sales-year` selects one file, one source snapshot, and one report period. Custom rule years must match. No cross-year pooling or automatic fallback occurs.

The [newer-sales audit](newer-sales.md) records actual schemas, publication dates, date ranges and anomalies. The newer binary vacant flag is explicitly adapted while raw values remain intact. Dates after snapshot retrieval are excluded from comparison eligibility and subject event displays, retained in source-wide coverage audit, and never silently corrected. MPROP characteristics can precede or follow a sale; neither timing establishes sale-date condition.

The reference subject produces 773 eligible sale rows / 755 other parcels in 2025 and 585 / 575 in 2026. Six are displayed for each. The original 2024 counts above are unchanged. Source-wide coverage counts include excluded records; comparison outcomes attribute each row to its first failed condition and are not counts of every issue present. Report JSON format version 2 includes the selected period, full coverage profile, and the corresponding annual source key.

## Location and condition review

The displayed set now has a separate [location/condition review](location-condition.md). Exact parcel geometry supports approximate straight-line centroid distances; it never changes eligibility, physical rank, or the display limit. All distance/source identities and the selected cohort's input hashes accompany the JSON. Missing or ambiguous geometry gives an unavailable distance, while corrupt source data stops a rebuild.

Five sale/current fields are checked for agreement, disagreement, or unresolved inputs. They establish neither condition nor renovation. Sale style remains a raw source description; building and finished-area measures remain separate. The subject and every displayed candidate retain an explicit not-established condition status with questions for dated evidence. The public MPROP file supplies no verified interior/maintenance measure, and legacy violation/raze fields are documented as unmaintained.

On the reference 2026 subject, all six distances are available (approximately 4.50–13.51 miles), and two homes have one differing recorded field each. Original candidate counts and order remain unchanged across all three periods. These facts help identify further review needs; they do not establish suitability for a particular valuation.

## Packet selection

The [evidence exporter](evidence-packet.md) preserves the original displayed set and order by default. Explicit subsets are limited to displayed parcels and disclose omitted displayed taxkeys. Full original HTML/JSON and the entire physical pool remain in the bundle; selecting a summary subset does not rerun matching or produce a valuation. Optional supplied notes are distinct from source facts and do not change any physical rank or inferred-condition status.
