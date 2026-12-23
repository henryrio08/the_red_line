# Location and condition review

Source review: December 23, 2026. This layer helps inspect the displayed physical matches. It does not select additional homes, change physical ranks, adjust prices, or rate neighborhoods.

## What the sources support

The live public MPROP API schema was inspected for location and condition fields. It exposes no coordinates and no verified maintenance/interior-condition field. The [city MPROP dictionary](https://city.milwaukee.gov/ImageLibrary/Public/GIS/MMDocumentation/MPROP_Documentation.pdf), pages 9 and 14, describes building type as a style code and marks violation/raze fields unmaintained. These fields cannot establish condition or renovation quality. Absence of a violation is not evidence of good condition. No owner, occupant, demographic, delinquency, or archival-grade attributes are used for this review.

For location, reuse exact-taxkey parcel polygons from the [city parcel service](https://publicmaps.milwaukee.gov/arcgis/rest/services/property/parcels_mprop/FeatureServer/2). Project each verified single parcel feature into EPSG:26916 and measure the straight-line distance between polygon centroids. This is an approximate parcel-center separation, not a building entrance, address geocode, route, travel time, neighborhood boundary, or amenity measure. Multipart parcels within one feature retain their full geometry; multiple returned parcel features are ambiguous and do not receive a point/distance. Preserve source geometry timestamps and retrieval dates separately.

For condition review, compare sale-file construction year, unit count, bedrooms, full baths, and half baths with corresponding current MPROP fields. Equal recorded values do not verify condition; unequal values can reflect corrections, timing, definitions, or physical changes. They do not prove renovation. Missing/invalid fields stay unresolved. Do not compare sale-file finished area directly with MPROP building area, which is a different measure. Show the raw sale-file style separately without inventing a current style match.

## Review contract

Reports use prepared local geometry and make no network requests. A separate preparation command obtains geometry for the subject and displayed candidates only. Each report records the actual geometry versions/checksums it used; missing geometry is distinct from a missing parcel, an ambiguous parcel, and invalid source data. A corrupt prepared cache stops report generation and preserves the previous completed report.

Distance is descriptive and never changes eligibility, rank, or the six-home display limit. Current physical ranking does not measure location suitability. Condition remains explicitly not established for every subject/candidate. A source-based checklist asks for dated evidence about sale-era repairs/renovations, interior/exterior condition, construction/layout, and location context. These are review questions, not completed observations or a condition score.
