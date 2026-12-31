# Find and choose a home on the map

The map has three ways to reach a property: city-wide search, a nearby list, and the parcel outlines themselves. Search and browsing read your checked local city snapshot. The city's map service supplies nearby geometry separately, so their dates can differ. [Setup and source controls](local-app.md) explain how to obtain a missing snapshot.

## Search an address or parcel ID

Use **Find a home** above the nearby list. These examples find the same checked record when that city snapshot is available:

- `10376 West Villa Avenue`
- `10376 Villa`
- `0730430000` or `073-0430-000`

Common direction and street words are normalized for matching. You can omit a direction or suffix, and ordered word prefixes work too. Existing address-substring searches still work. Recorded addresses remain unchanged on screen. Parcel IDs retain their leading zeroes; use all ten digits for an exact ID search.

Search lists at most twenty records and gives the full match count. A shared address can belong to several parcels. Review the address, parcel ID and assessment year, then choose **Select property**. Even a single result needs that choice. For no matches, shorten the street address or check the complete parcel ID. This is conservative text matching against saved records; it does not geocode a location, infer a mistyped address or search outside Milwaukee.

## Browse the area already on screen

Expand **Browse this area** after zooming close enough to load parcel outlines. The list groups loaded outlines by parcel ID, sorts their labels and displays eight properties per page. **Previous parcels** and **Next parcels** move through those pages. The filter searches the displayed address text and parcel digits; grouped ten-digit IDs work here too. Use city-wide search above for written-out street words or a property beyond the loaded map.

The list includes loaded outlines whose bounding rectangles intersect the view. It can include a candidate whose actual polygon is outside the screen. It excludes outlines entirely within the prepared map cushion but away from the current view. Counts describe these loaded candidates, not a complete inventory of homes or a measured neighborhood boundary. A slow or incomplete map response can leave fewer candidates available; the map status retains that qualification.

Labels come from a separately checked MPROP city snapshot. The list's footer gives its source modification and retrieval times; the map status gives the geometry check time. An assessment year is a recorded attribute, not the date a home sold or an inspection occurred. Missing labels fall back to parcel numbers. Missing or duplicate current records stay explicit; the app does not choose an arbitrary duplicate as the property's identity.

## Locate before selecting

Each nearby row has two actions:

| Action | What happens |
| --- | --- |
| **Locate** | Fit the map to that parcel's already loaded outlines and show a dashed amber preview. Your property facts, report and notes stay open. |
| **Select** | Request the exact parcel's checked property facts through the normal protected property-selection flow. |

The preview card identifies its parcel and loaded-outline count. It does not fetch missing geometry or claim that every part of a parcel is loaded. **Select this property** uses the same selection flow as the list and search. A known missing/duplicate current record can be previewed but cannot be selected as a unique record. Closing the preview returns keyboard focus to the original action, or the nearby-list heading if that action has been replaced.

The active subject remains red, a comparison location is purple, and a browsing preview is dashed amber. These overlays allow clicks through to the actual parcel paths. Hovering or focusing an outline highlights its target and reveals the recorded address/ID label. Focusable outlines support keyboard selection. On a phone, the preview sits below the map so its controls remain reachable.

If an editor or supplied packet notes are open when you select a different property, choose whether to keep the current workspace or switch. Save notes you want to keep before confirming. Cancelling or a failed property load retains the current work. A successful confirmed switch clears temporary inputs as described in [the app guide](local-app.md). Locating alone never activates a switch.

## When address labels cannot update

Parcel geometry remains usable while labels load. A label request has an eight-second browser deadline. Failure retains earlier labels with their checked source dates, or parcel-number fallbacks when none are available. **Retry address labels** retries labels independently of **Check outlines**, which checks map geometry. Incomplete or invalid batches cannot replace the previous checked label cache. The app does not automatically acquire missing property snapshots from a browsing request.

Browser and Python label caches each retain at most 2,000 selected records. A batch has at most 500 unique parcel IDs, matching the geometry limit. Label caches are browsing aids; frozen reports and evidence packets keep their original source versions and bytes.

## Follow the code

1. `property_lookup.search_properties` uses shared matching from `src/property_finder.py` for city-wide search.
2. `LocalApp.map_labels` loads the checked city snapshot. `PropertyLabelCache.labels` projects only the requested public address fields, with explicit missing/duplicate states.
3. `serve.py` exposes the bounded read-only `/api/map/labels` route.
4. `templates/property_picker.js` validates replies, updates tooltip labels, renders nearby pages and manages previews. `property_map.js` supplies its already loaded layers.
5. **Select** calls `openMapProperty` in `app.js`, retaining the existing notes-preserving workspace decision and authoritative exact-key lookup.

The [learning inventory](learning-guide.md#learn-property-discovery) explains every new function and method. The [file guide](file-guide.md#finding-homes-by-address-and-parcel-identifier) records each file's changes and purpose.

## Verification

Invented-data tests cover matching, exact IDs, source changes, duplicate/missing records, bounded caches, complete-response validation, paging, filtering, delayed replies, plain-text labels, preview versus selection, focus return and disabled-control restoration. The full local suite passes 267 tests across 34 modules.

The isolated Mac browser check covered twelve invented parcels, paging/filtering, keyboard outline selection, shared-address ambiguity and keep/cancel/confirmed switching. An unsaved invented note survived locating another parcel and cancelling selection. The preview fit both 390- and 320-pixel layouts without page overflow; selection opened the intended parcel.

Real saved city data resolved the three example queries to `0730430000`. The browser labeled all 120 loaded outlines around the reopened frozen subject. Locating `10384 W VILLA AV` previewed parcel `0730431000` while the report for `10376 W VILLA AV` stayed open. No real notes or evidence were created by this check. Counts refer to the observed checked envelope and change with the view. Windows/Linux CI verifies code separately from native Windows browser interaction. Current source/release limits remain in [release status](release-status.md).


## Recognize the selected home

The active parcel has a solid red outline, a white halo that separates it from nearby lines, and one persistent address label with its parcel ID. The label uses the active checked/frozen identity. It is anchored at the geometry's bounding-box center to help you find the outline; it does not identify a surveyed entrance or exact building position. Multiple returned shapes share one label. Missing/empty geometry leaves facts available and says Location unavailable rather than placing an invented marker.

The map toolbar keeps the selected address in its return control. It reports whether the label is in view, off screen, still locating or unavailable. **Selected home** returns to the checked subject and closes a browsing preview. Clicking/keyboard-activating its already selected outline does the same, keeping frozen property facts and open notes. Long addresses can shorten inside the narrow toolbar; the full address remains in the map label, selected-home summary and property panel.

The outline key distinguishes solid red selected geometry, thin green nearby parcels, dashed amber previews and purple comparisons. A preview is a browsing choice; a comparison was selected under the frozen report's physical rules. Nearby homes do not become comparisons when you hover or locate them.

Inside **Browse this area**, the selected-home summary remains visible when its row is on another page, filtered out or outside loaded candidates. **Show selected in list** clears the nearby filter, reaches its page and focuses the selected row. That control is hidden when the selected parcel is outside those loaded nearby candidates. **Return to selected home** uses its checked geometry even if its nearby row is unavailable. A selected row says Selected home, and its Selected action is disabled.

Hovering a row or focusing one of its controls highlights matching loaded outlines. Focusing/hovering an outline also highlights its visible row. These highlights do not move the map or change evidence. A located row says Preview only while its amber preview is open. Nearby candidates update for the current screen position before source requests finish, including when retained old geometry no longer intersects the screen.

The selected-home browser check retained an unsaved invented note through preview/return and panning. It verified filtered selected-row recovery, offscreen guidance, empty nearby candidates after panning away, and 390/320-pixel layouts without horizontal overflow. The toolbar stayed 44 pixels tall; the 320-pixel preview was 284 pixels wide. With real city data, 116 checked surrounding outlines supplied 57 nearby candidates in the observed subject view. Show selected in list reached page five while the original 2024 report facts remained frozen. Those counts describe that particular view and are not neighborhood totals.
