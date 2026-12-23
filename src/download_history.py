"""Download Milwaukee's historical areas and optionally one exact parcel's geometry."""

import argparse
from pathlib import Path

from history_sources import DEFAULT_HISTORY, download_archive, download_parcel


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--taxkey", help="Also acquire the selected property's geometry")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_HISTORY)
    parser.add_argument("--refresh", action="store_true", help="Save new versions while retaining earlier snapshots")
    args = parser.parse_args()
    try:
        _, archive = download_archive(args.output_dir, args.refresh)
        print(f"Verified {archive['feature_count']} Milwaukee {archive['map_year']} historical areas")
        if args.taxkey is not None:
            _, parcel = download_parcel(args.taxkey, args.output_dir, args.refresh)
            print(f"Verified {parcel['feature_count']} parcel matches for {parcel['taxkey']}")
    except (OSError, ValueError) as error:
        parser.exit(1, f"Could not prepare historical geography: {error}\n")


if __name__ == "__main__":
    main()
