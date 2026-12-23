# Historical cards: sources and geographic method

Checked December 23, 2026. The cards connect a current city parcel shape with digitized archival areas, then explain the result using sourced text templates. Historical categories are records of discriminatory appraisal practices, not present-day descriptions of residents or home quality.

## Verified sources

- **Parcel geometry:** City of Milwaukee [Parcels - MPROP_full layer](https://publicmaps.milwaukee.gov/arcgis/rest/services/property/parcels_mprop/FeatureServer/2). Query by exact ten-digit `TAXKEY`, requesting only parcel identity, object ID, geometry timestamp, and the polygon in longitude/latitude. The service describes stacked condominium polygons, so an address or footprint cannot substitute for parcel identity. A sample query for `0730430000` returned one matching feature. Its geometry timestamp is from 2019; retrieval today does not establish that its geometry was revised today.
- **Historical areas:** Mapping Inequality's current [Milwaukee city download](https://dsl.richmond.edu/panorama/redlining/data/WI-MilwaukeeCo) points to [Milwaukee Co. 1937 GeoJSON](https://dsl.richmond.edu/panorama/redlining/static/citiesData/WIMilwaukeeCo1937/geojson.json). The project currently identifies city ID 201 and year 1937. Use that source date, not the 1938 date found in some older secondary references. The download contains 114 features: 10 A, 29 B, 49 C, 24 D, and two without an A–D grade. Retain nonresidential categories instead of treating them as missing grades or assigning them a residential grade.
- **Interpretation:** Robert K. Nelson's [Mapping Inequality introduction](https://dsl.richmond.edu/panorama/redlining/introduction) explains that HOLC evaluations included residents' race, ethnicity, and class. Present historical labels as archival language. A polygon match alone does not establish why an individual property received a modern assessment or appraisal.
- **Milwaukee civic history:** UWM Libraries' [Open Housing account](https://uwm.edu/marchonmilwaukee/keyterms/open-housing/) documents Vel Phillips's housing legislation, the NAACP Youth Council's 1967–68 campaign, and Milwaukee's April 30, 1968 open-housing ordinance. This is city-wide context; it does not establish that a march or particular event occurred on the selected parcel.

The archive's older guessed download path returned HTML rather than GeoJSON. The current route above was obtained from the official site's download implementation and checked directly. Downloaders must reject HTML/error responses, not save them as an empty map.

Some graded area labels have an `S-` prefix, such as `S-D1`. Preserve those labels and their recorded grades; the prefix does not make them nonresidential. All 114 downloaded source polygons passed validity checks without repair.

## Attribution and use

Mapping Inequality's [download terms](https://dsl.richmond.edu/panorama/redlining/data) and [FAQ](https://dsl.richmond.edu/panorama/redlining/contactus) distinguish public-domain archival scans from digitized spatial data licensed [CC BY-NC 2.5](https://creativecommons.org/licenses/by-nc/2.5/). Preserve attribution and the noncommercial license with cached geometry, card citations, and exported audits. This project uses the spatial data for educational/community research. Commercial reuse needs a separate licensing decision.

Credit Mapping Inequality: Redlining in New Deal America, Robert K. Nelson, LaDale Winling, et al., University of Richmond Digital Scholarship Lab. Credit parcel geometry to Milwaukee DOA.ITMD.GIS. Curated prose paraphrases linked sources; do not copy long passages or reproduce discriminatory archival statements as the app's own voice.

## Matching contract

Use full parcel/archival polygon intersections. Preserve every matching historical area and the uncovered portion; do not reduce mixed parcels to a centroid grade. A property outside digitized coverage is **outside this map's coverage**, not evidence that discrimination never occurred there. A missing parcel, absent local history download, invalid geometry, or ambiguous parcel match is a distinct state.

Check input coordinate systems, geometry validity, unique historical area IDs, city identity, grade/category fields, and complete responses. Project longitude/latitude into a metric coordinate system before area/distance calculations. Record the projection, source checksums, retrieval dates, and the matching method. These are approximate intersections of a modern parcel with georeferenced historical lines, not measured boundaries of historical lending decisions.

Keep the first narrative deterministic: mapped category and coverage; what the discriminatory grading system represented; and explicitly city-wide open-housing history. Local area-description excerpts can follow after individual records have been reviewed and cited. No model-generated local events or automatic causal explanations are included.

## First reviewed local excerpt

The [D5 transcription](https://dsl.richmond.edu/panorama/redlining/static/citiesData/WIMilwaukeeCo1937/areaDescriptions/D5.json), clarifying remarks field `5`, was reviewed on December 23. It uses racist and antisemitic characterizations of Black and Jewish residents. The card paraphrases that documented appraisal prejudice. It is tied to archive area ID `6305`, label `D5`, grade `D`, and the 1937 source; it appears only for parcels intersecting that area. The card links both the [reader view](https://dsl.richmond.edu/panorama/redlining/map/WI/MilwaukeeCo/area_descriptions/D5) and transcription. No current neighborhood name or resident identity is inferred.

## Implemented intersection details

The implementation uses `EPSG:26916` (NAD83 / UTM zone 16N) and explicit longitude/latitude input axis order. It divides each intersected area by the projected modern parcel area. Overall coverage is the union of intersections; source overlaps are reported separately. Every positive-area match remains in the audit, and a boundary-only touch does not assign a grade. Percentages are approximate.

A 25-metre proximity check flags parcels close to digitized boundaries for original-map review. This is a chosen review heuristic, not a claim that georeferencing error is 25 metres. Historic boundaries, modern parcel revisions, and source timestamps constrain interpretation even for a full polygon match. No centroid or most-common-grade shortcut is used.
