# Comparison homes: first research cohort

Defined December 23, 2026. This is an inspectable selection of physically similar recorded homes with historical sales. It supports investigating comparisons across the City of Milwaukee. It does not estimate a current value, apply price adjustments, or establish a causal amount of discrimination.

## Sources and timing

Use the already audited MPROP and 2024 valid-sales snapshots described in [the property notes](property-data.md). The city's [Assessor data page](https://city.milwaukee.gov/assessor/data) links annual sales files. The [MPROP dictionary](https://city.milwaukee.gov/ImageLibrary/Public/GIS/MMDocumentation/MPROP_Documentation.pdf), Appendix A, identifies assessment class `1` as residential and `5` as condominium.

Match physical characteristics from the same MPROP snapshot for both the subject and candidate properties. Its `BLDG_AREA` and the sales file's `FinishedSqft` are different recorded measures; do not substitute them or compute an adjustment using an assumed equivalence. Show the selected sale's raw finished-area field separately. MPROP characteristics can be later than the sale, so the record cannot establish a home's condition when sold. A known construction year after the selected sale year excludes that candidate.

These sales occurred in 2024, even when retrieved in 2026. They are historical research examples, not recent local appraisal comparables. The [OCC's consumer guidance](https://www.helpwithmybank.gov/help-topics/mortgages-home-equity/appraisals/appraisal-disagree.html) describes supplying factual corrections and relevant comparison properties when questioning an appraisal, and emphasizes recent relevant sales. This dataset alone cannot establish suitability for a current valuation review. No lender submission or complaint is generated.

## Explicit default rules

The tracked [rule file](../content/comparison_rules.json) records the method version and resolved settings. These are initial project choices, not a professionally calibrated appraisal standard.

- Subject: one recorded unit, residential assessment class `1`, usable positive building/lot areas, plausible construction and assessment years, positive bedrooms/full baths, and a known nonnegative half-bath count. Missing and unknown zero structural fields do not become exact matches.
- Sale candidate: a different parcel, a 2024 sale with positive finite price, `Residential` property type, one recorded unit at sale, and not sold as vacant land. It must match exactly one current property record with the same assessment year as the subject and pass the same physical-field checks.
- Physical windows: building area within 25% of the subject, construction year within 20 years, bedrooms within one, full baths equal, half baths within one, and lot area within 50%. Bounds are inclusive. The search does not silently widen these windows when results are scarce.
- City-wide scope: no neighborhood, ZIP, historical grade, applicant/resident characteristics, or assessment amount is used to select or rank physical matches. Sale prices must be valid positive numbers, but their magnitude is not used for the physical windows or ranking. This allows inspection beyond immediate neighbors; location, condition, renovation, construction style, and amenities still require separate review.
- One displayed sale per parcel: keep its latest eligible sale in 2024. Same-date ties use the highest source API row ID, not the price or `PropertyID`. Preserve the alternative eligible rows in the audit rather than treating them as extra independent homes.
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

The full suite has 70 tests. Real report generation and browser checks verified six displayed homes, rule/exclusion details, the first sale's source details, the unsupported commercial state, preserved history cards, and no page overflow at 390 pixels. Execution and browser checks were on the development Mac; Windows commands remain the user's local step.
