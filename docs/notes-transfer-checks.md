# Notes import and download checks

Checked December 25, 2026. Tests use invented parcels and synthetic observations, never a real homeowner's notes.

## Confirmed saved-file workflow

A dedicated Chrome tab opened the generated notes editor. A synthetic purpose, dated observation, source reference, emoji and literal markup were entered through the UI. Clicking Download notes JSON produced an actual file in the local Downloads folder, not just a status message. The file parsed as format-version-1 notes for the correct subject/year. Emoji and literal markup survived unchanged.

The saved file then passed the authoritative Python validator and the real packet exporter. The packet ZIP contained exactly the saved notes bytes, and their manifest checksum matched. The summary escaped markup as text and retained the unverified-observation label. This confirms one Chrome-on-Mac download-to-packet path; it does not establish that every browser or canceled save dialog succeeds.

## File-picker limit

The browser automation attachment call also stalled in Chrome. The previous in-app attachment failure was therefore not resolved by changing test browsers. No successful picker import is claimed. Browser-extension file-URL access was not changed automatically. Native-window focus did not provide a reliable isolated picker during this run. The application-level import logic remains separately testable with synthetic File-like objects.

Further checks focus on malformed/wrong-context/oversized files, canceled save state, asynchronous imports, failed download setup, and preserving the current form. Record code-unit results separately from actual browser file selection and saved-file observations.
