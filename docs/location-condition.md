# Location and condition review

Source review: December 23, 2026. This layer helps inspect the displayed physical matches. It does not select additional homes, change physical ranks, adjust prices, or rate neighborhoods.

## What the sources support

The live public MPROP API schema was inspected for location and condition fields. It exposes no coordinates and no verified maintenance/interior-condition field. The [city MPROP dictionary](https://city.milwaukee.gov/ImageLibrary/Public/GIS/MMDocumentation/MPROP_Documentation.pdf), pages 9 and 14, describes building type as a style code and marks violation/raze fields unmaintained. These fields cannot establish condition or renovation quality. Absence of a violation is not evidence of good condition. No owner, occupant, demographic, delinquency, or archival-grade attributes are used for this review.

For location, reuse exact-taxkey parcel polygons from the [city parcel service](https://publicmaps.milwaukee.gov/arcgis/rest/services/property/parcels_mprop/FeatureServer/2). Project each verified single parcel feature into EPSG:26916 and measure the straight-line distance between polygon centroids. This is an approximate parcel-center separation, not a building entrance, address geocode, route, travel time, neighborhood boundary, or amenity measure. Multipart parcels within one feature retain their full geometry; multiple returned parcel features are ambiguous and do not receive a point/distance. Preserve source geometry timestamps and retrieval dates separately.

For condition review, compare sale-file construction year, unit count, bedrooms, full baths, and half baths with corresponding current MPROP fields. Equal recorded values do not verify condition; unequal values can reflect corrections, timing, definitions, or physical changes. They do not prove renovation. Missing/invalid fields stay unresolved. Do not compare sale-file finished area directly with MPROP building area, which is a different measure. Show the raw sale-file style separately without inventing a current style match.

## Review contract

Reports use prepared local geometry and make no network requests. A separate preparation command obtains geometry for the subject and displayed candidates only. Each report records the actual geometry versions/checksums it used; missing geometry is distinct from a missing parcel, an ambiguous parcel, and invalid source data. A corrupt prepared cache stops report generation and preserves the previous completed report.

Distance is descriptive and never changes eligibility, rank, or the six-home display limit. Current physical ranking does not measure location suitability. Condition remains explicitly not established for every subject/candidate. A source-based checklist asks for dated evidence about sale-era repairs/renovations, interior/exterior condition, construction/layout, and location context. These are review questions, not completed observations or a condition score.

## Implementation and Windows commands

Use the same selected year, rule file, and geometry directory for preparation and report generation. After downloading the property and selected sales snapshots:

```powershell
.\.venv\Scripts\python.exe src\prepare_comparison_locations.py --taxkey "0730430000" --sales-year 2026
.\.venv\Scripts\python.exe src\property_lookup.py --taxkey "0730430000" --sales-year 2026
Start-Process .\reports\property_0730430000_sales_2026.html
```

The geometry command reuses checked local copies; `--refresh` acquires new immutable versions. Queries publish independently, so successful parcels can remain cached if a later query fails. Rebuild the report after preparation. Different comparison settings can select a different displayed set and require another preparation run. Existing reports never trigger background downloads.

JSON format version 2 gains the additive `comparison_review` object, which has its own format version 1. It retains source audits, metric centroid coordinates, distance method/software, descriptive distances, raw field checks, questions, and exact comparison-input hashes. Only displayed candidates are enriched; the full physical pool remains in `comparison_homes`. Condition is not established and new observations are not saved. Open desired location/source details before printing.

## Reference verification

All three annual reference reports retain the same candidate counts and order as before review. All six distances are available in each. The 2026 distances range from about 4.50 to 13.51 miles; two candidates have one sale/current disagreement each, including full baths recorded as two at sale versus one in MPROP for rank three. Differences are review questions, not findings about which record is correct. The commercial subject retains no residential comparisons and its four history cards.

All 155 tests pass across twenty-four modules. Browser checks verified six distance/condition summaries, an expanded disagreement table, distinct geometry and retrieval dates, the evidence checklist, no captured console warnings/errors, and no page overflow at 390 pixels. The development checks ran on Mac; Windows execution remains local to the user's computer.
