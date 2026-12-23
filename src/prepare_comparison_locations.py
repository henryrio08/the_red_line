"""Prepare exact parcel geometry for the subject and displayed physical comparisons."""

import argparse
from datetime import date
from pathlib import Path

from comparison_homes import build_comparisons
from download_properties import DEFAULT_SNAPSHOTS, load_snapshot
from history_sources import DEFAULT_HISTORY, download_parcel
from property_sources import SUPPORTED_SALES_YEARS


def prepare_locations(comparisons, root=DEFAULT_HISTORY, refresh=False, download=download_parcel, progress=None):
    """Acquire only the explicit displayed set; each parcel retains its immutable versions."""
    keys = [comparisons["subject_taxkey"]] + [candidate["taxkey"] for candidate in comparisons["candidate_pool"] if candidate["displayed"]]
    sources = []
    for key in dict.fromkeys(keys):
        _, metadata = download(key, root, refresh)
        sources.append(metadata)
        if progress:
            progress(key, metadata["feature_count"])
    return sources


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--taxkey", required=True)
    parser.add_argument("--sales-year", type=int, choices=SUPPORTED_SALES_YEARS, default=2024)
    parser.add_argument("--snapshot-dir", type=Path, default=DEFAULT_SNAPSHOTS)
    parser.add_argument("--history-dir", type=Path, default=DEFAULT_HISTORY)
    parser.add_argument("--comparison-rules", type=Path)
    parser.add_argument("--refresh", action="store_true", help="Acquire new parcel versions; retain older snapshots")
    args = parser.parse_args()
    try:
        properties, property_meta = load_snapshot("mprop", args.snapshot_dir)
        sales, sales_meta = load_snapshot(f"sales_{args.sales_year}", args.snapshot_dir)
        comparisons = build_comparisons(properties, sales, args.taxkey, args.comparison_rules, args.sales_year,
                                       date.fromisoformat(sales_meta["retrieved_at_utc"][:10]))
        if (comparisons["inputs"]["mprop_csv_sha256"] != property_meta["csv_sha256"]
                or comparisons["inputs"]["sales_csv_sha256"] != sales_meta["csv_sha256"]):
            raise ValueError("Comparison inputs do not match the verified snapshots")
        sources = prepare_locations(comparisons, args.history_dir, args.refresh,
                                    progress=lambda key, count: print(f"Verified {key}: {count} parcel feature(s)", flush=True))
        print(f"Prepared {len(sources)} parcel queries. Rebuild the property report to include location review.")
    except (OSError, ValueError) as error:
        parser.exit(1, f"Could not prepare comparison locations: {error}\n")


if __name__ == "__main__":
    main()
