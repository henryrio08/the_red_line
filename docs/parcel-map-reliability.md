# When the city's parcel service is slow

The map now separates **reading saved outlines on your computer** from **checking the city's public service**. It can reuse a previously checked view after restarting the app. Search, reports, notes and packets do not wait for the browsing worker.

## What you will see

| Situation | Map behavior |
| --- | --- |
| One checked area contains the screen and was checked within 15 minutes | Read its saved outlines immediately; show the original check time. |
| A saved view is older, but no more than seven days old | Show dated saved outlines while one background check runs. |
| No saved view exists | Show progress without locking the property/evidence panel. |
| The city times out or returns a broken response | Keep saved/previously displayed shapes, label coverage potentially incomplete and offer Retry. |
| The city returns no matching shapes | Keep an earlier nonempty view; do not infer that no properties exist. |
| You pan while a request is pending | Cancel the old browser request/timer; ignore late responses. No obsolete server work is queued. |
| Many tabs/retries ask at once | Share one browsing worker. After a failure, respect a 30-, 60- or 120-second cooldown. |
| The disk cannot save a new checked view | Use it for this session and explain that it could not be saved. |

**Check outlines** explicitly checks the current area without reloading your report/editor, even when it is recent. **Retry parcel outlines** also appears after a failed/empty check. The browser reuses one recently checked enclosing area for nearby pans and zoom-ins. Beyond it, the server looks for one enclosing saved window before starting another source check. Existing shapes can stay visible at their original coordinates while the new window is incomplete. The status retains their earlier check time.

The date is when the source response was checked, not the date every parcel boundary changed. Source geometry timestamps remain separate fields. These are browsing outlines, not a street map or a live sales feed.

## What is saved, and why

`reports/app/parcel_views/` contains at most twelve checked nonempty views, capped at four MiB per view. The entire `reports/` directory is already ignored by Git. This cache does not require an account, environment variable, new package or background operating-system task.

Each entry has its exact bounds, pinned public source, check time, source/displayed/outside counts and owner-free geometry. Reads verify its checksum, field contract, date, duplicate identifiers and actual polygon intersections. Broken, changed, expired or wrongly sourced entries are ignored. A checksum detects changed bytes; it is not a publisher signature or a defense against someone deliberately rewriting a local cache and its checksum.

A complete new file replaces the old one atomically. Empty/failed responses cannot replace a checked nonempty view. Space is made before writing, so a locked old cache file cannot make the folder grow without limit. Only filenames owned by this cache are pruned. Normal server shutdown/restart leaves completed entries available.

The city worker uses verified HTTPS, a six-second socket timeout and bounded reads. A socket timeout does not guarantee the entire count-plus-geometry operation finishes in six seconds. The browser separately limits each local HTTP request to eight seconds and stops automatic progress polling after twenty waits. The server keeps at most one active browsing job, with no queue; retry can resume progress later.

## How the files fit together

```mermaid
flowchart LR
    B[Browser asks for one view] --> C[ParcelViewCache checks local data]
    C --> D[Return saved outlines or progress immediately]
    C --> W[At most one browsing worker]
    W --> S[City count and complete geometry]
    S --> V[Validate source and geometry]
    V --> A[Atomically save a nonempty view]
    A --> C
    D --> B
```

`property_map.py` still owns source-count and geometry checks. `parcel_cache.py` handles bounded storage, background work and cooldowns. `LocalApp.map_view` owns one instance; the explicit HTTP view route exposes only bounds and an optional `refresh=1`. `property_map.js` cancels obsolete reads and polls for current progress. A forced refresh is sent on the first retry only; progress polls cannot repeatedly restart source work. The stable map canvas and overlay retry control prevent status text from changing the map extent and causing more requests.

Selected property facts and frozen reports use their existing checked source/cache workflows. Browsing this map does not change comparison ranks, notes, report source versions or packet contents. There is no bulk prefetch of every city parcel.

## Repeat the isolated browser check

From the repository in Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe tests\preview_parcel_cache.py
```

Open the printed address, normally `http://127.0.0.1:8769/`. This preview is labeled **TEST ONLY** and uses invented evidence in a temporary directory. It makes no city requests. The normal app on port 8767 and its real data are separate.

Wait for one invented outline, open Saved reports, reopen the invented report and prepare its notes editor. Type a clearly invented test note. In a second PowerShell window, change the printed state file (the default path is used here):

```powershell
@{ mode = "fail"; delay_seconds = 3; offset_seconds = 901 } |
    ConvertTo-Json | Set-Content "$env:TEMP\red-line-parcel-preview-state.json" -Encoding utf8
```

Choose Check outlines. The saved view should remain with its date/cooldown, and the unsaved note should remain unchanged. Ordinary movements within recent prepared coverage intentionally make no new source call. `offset_seconds` advances only the fixture's clock; it does not change the computer clock. To simulate recovery after cooldown:

```powershell
@{ mode = "ok"; delay_seconds = 2; offset_seconds = 961 } |
    ConvertTo-Json | Set-Content "$env:TEMP\red-line-parcel-preview-state.json" -Encoding utf8
```

Choose Retry. Saved geometry should remain while the replacement check runs, then receive a new check time. For an empty response, use `mode = "empty"`, `delay_seconds = 1` and `offset_seconds = 1862`, then choose Check outlines again. Close the preview and stop its terminal with Ctrl+C when done. Its temporary reports/cache are disposable; do not put real observations in this fixture. The state reader accepts the UTF-8 BOM produced by older Windows PowerShell versions.

## Verified at this checkpoint

All 255 local tests pass across 33 modules. The first background-map checkpoint passed Windows/Linux in [GitHub run 52922828522](https://github.com/henryrio08/the_red_line/actions/runs/52922828522). Tests cover cache identity/expiry, concurrent clients, cooldowns, malformed/partial responses, failed writes/pruning, source bounds, cancelled/late browser reads, deadlines and bounded polling.

The isolated Mac browser kept one outline and an unsaved invented note through timeout, retry, recovery and empty results. The editor URL stayed the same. Map dimensions remained 778 × 324 pixels through status/retry changes. At 390 and 320 pixels, document width stayed contained and retry remained reachable.

A separate real city check returned local progress in 0.0053 seconds and eight checked outlines on the next poll. After restarting the real server, the same eight outlines and original check timestamp loaded from disk in 0.012 seconds. These are observations from that run, not an uptime or performance guarantee. Unvisited/expired views still depend on the public service. [Release status](release-status.md) records later verification.


The final correction also passed all 245 tests on Windows/Linux in [GitHub run 52924031551](https://github.com/henryrio08/the_red_line/actions/runs/52924031551), code checkpoint `f7111d5`. A forced refresh of a still-recent cache now keeps its pending/failed state visible until recovery. The final real browser checked 57 initial-window outlines and 79 in the selected report's window, while its six frozen comparisons stayed unchanged. The isolated preview was closed after verification.


## Smoother pans and zooms

New source checks include a modest cushion of 20% of the viewport width/height on each side, clipped to city/size limits. If that cushion would exceed the 500-shape count limit, the worker checks the exact screen rectangle instead. No shapes are silently truncated. The API's checked bounds and counts describe the prepared area, which may extend beyond the visible screen. No union of partial windows is treated as a complete checked envelope.

Within a recent loaded area, movement needs no HTTP. For other views, the server chooses the most recently checked enclosing entry, including entries saved before restart. Its content version lets the browser skip duplicate geometry work. When data changes, unchanged parcel paths retain their tooltip, keyboard behavior and identity; only changed/removed/new features are replaced. Native Leaflet still performs the actual zoom projection/animation. The 180-ms movement pause, real-canvas resize observation and stable compact controls reduce extra waits and redraws.

The isolated browser started with two invented source calls. A pan, zoom-in and zoom-out inside prepared coverage left the count at two and preserved the same editor URL/unsaved note. Moving beyond that area added one count-plus-geometry check; an explicit Check outlines added another, for six calls total. At 390/320 pixels the toolbar stayed 44 pixels tall and the document stayed within screen width. The renderer driver also checks that one change in 500 features replaces one layer rather than all 500.

A real buffered source check returned 20 checked outlines. A nearby request reused the same check time and content version in 0.004 seconds, with no background refresh. This is an observed run, not an uptime/performance guarantee. The first smooth-map checkpoint `f051e13` passed all 255 tests on Windows/Linux in [GitHub run 53035865725](https://github.com/henryrio08/the_red_line/actions/runs/53035865725).

The preview additionally prints an invented source-call JSONL log next to its state file. Read its line count before/after movements to distinguish reuse from a new query. Those are fixture calls, not public city traffic. Desktop and phone previews remain separate from real evidence.


The final code checkpoint `c04b494` also passed all 255 tests on Windows/Linux in [GitHub run 53036911245](https://github.com/henryrio08/the_red_line/actions/runs/53036911245). The final real browser reused a checked area while zooming around the frozen 2024 subject report. All six frozen reports and the existing price history remained unchanged. The isolated fixture was closed after verification.
