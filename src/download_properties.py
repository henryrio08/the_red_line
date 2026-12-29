"""Save verified, immutable local snapshots of selected city property/sales fields."""

import argparse
import csv
import json
import re
import tempfile
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

from hmda import PROJECT_ROOT, file_sha256, write_json
from property_sources import SOURCES, fetch_action, normalize_taxkey, read_resource
from sales_periods import profile_sales
from conveyances import profile_conveyances


DEFAULT_SNAPSHOTS = PROJECT_ROOT / "data/raw/property_snapshots"


def validate_page(result, fields, previous_id, expected_total, page_size):
    """Check exact totals, selected schema, and strictly ordered API row IDs."""
    total = result.get("total")
    if type(total) is not int or total < 1 or result.get("total_was_estimated") is not False:
        raise ValueError("The city API did not supply an exact positive row count")
    if expected_total is not None and total != expected_total:
        raise ValueError("The source row count changed during download; retry later")
    schema = result.get("fields")
    if (not isinstance(schema, list) or any(not isinstance(field, dict) for field in schema)
            or [field.get("id") for field in schema] != list(fields)):
        raise ValueError("The selected property schema changed or is incomplete")
    if any(field.get("type") != ("int" if field["id"] == "_id" else "text") for field in schema):
        raise ValueError("The selected property field types changed")
    records = result.get("records")
    if not isinstance(records, list) or len(records) > page_size or result.get("records_truncated"):
        raise ValueError("The city API returned an invalid or truncated page")
    for row in records:
        if not isinstance(row, dict) or set(row) != set(fields):
            raise ValueError("A property row has missing or unexpected fields")
        row_id = row["_id"]
        if type(row_id) is not int or row_id <= previous_id:
            raise ValueError("Property API row IDs repeat or are out of order")
        if any(value is not None and not isinstance(value, str) for key, value in row.items() if key != "_id"):
            raise ValueError("Expected text or missing values in property fields")
        previous_id = row_id
    return records, total, previous_id


def load_snapshot(name, root=DEFAULT_SNAPSHOTS, snapshot_id=None):
    """Verify a completed explicit version or the latest local snapshot without changing its pointer."""
    if name not in SOURCES:
        raise ValueError('Select a supported property source')
    directory = root / name
    if snapshot_id is None:
        pointer = json.loads((directory / "latest.json").read_text(encoding="utf-8"))
        snapshot_id = pointer.get("snapshot_id") if isinstance(pointer, dict) else None
    if not isinstance(snapshot_id, str) or not re.fullmatch(r"[0-9]{8}T[0-9]{12}Z", snapshot_id):
        raise ValueError("Invalid property snapshot pointer")
    snapshot = directory / snapshot_id
    metadata = json.loads((snapshot / "metadata.json").read_text(encoding="utf-8"))
    definition = SOURCES[name]
    if not isinstance(metadata, dict) or (
        metadata.get("format_version"), metadata.get("dataset"), metadata.get("resource_id"),
        metadata.get("fields"), metadata.get("snapshot_id"), metadata.get("complete")
    ) != (1, name, definition["resource_id"], list(definition["fields"]), snapshot_id, True):
        raise ValueError("The property snapshot does not match its source contract")
    csv_path = snapshot / "records.csv"
    if metadata.get("csv_sha256") != file_sha256(csv_path):
        raise ValueError("Property snapshot CSV does not match its audit")
    with csv_path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != list(definition["fields"]):
            raise ValueError("Property snapshot CSV columns do not match its audit")
        count = sum(1 for _ in reader)
    if type(metadata.get("row_count")) is not int or count != metadata["row_count"]:
        raise ValueError("Property snapshot row count does not match its audit")
    if definition.get("sales_year") is not None:
        period = profile_sales(csv_path, definition["sales_year"], date.fromisoformat(metadata["retrieved_at_utc"][:10]))
        stored = metadata.get("sales_period_profile")
        if stored is not None and stored != period:
            raise ValueError("Sales coverage does not match its snapshot audit")
        metadata = {**metadata, "sales_period_profile": period,
                    "sales_period_profile_origin": "stored snapshot audit" if stored is not None else "computed from verified legacy CSV"}
    if name == 'conveyances':
        profile = profile_conveyances(csv_path, date.fromisoformat(metadata['retrieved_at_utc'][:10]))
        if metadata.get('conveyance_profile') != profile:
            raise ValueError('Transfer coverage does not match its snapshot audit')
    return csv_path, metadata


def download(name, root=DEFAULT_SNAPSHOTS, refresh=False, fetch=fetch_action, page_size=5000, progress=None):
    """Publish a latest pointer only after a complete, checked acquisition succeeds."""
    if name not in SOURCES or type(page_size) is not int or not 1 <= page_size <= 5000:
        raise ValueError("Select a supported source and page size between 1 and 5000")
    directory = root / name
    if (directory / "latest.json").exists() and not refresh:
        return load_snapshot(name, root)
    source = read_resource(name, fetch)
    definition = SOURCES[name]
    fields = definition["fields"]
    started = datetime.now(timezone.utc)
    snapshot_id = started.strftime("%Y%m%dT%H%M%S%fZ")
    directory.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".pending-", dir=directory) as temporary_name:
        temporary = Path(temporary_name)
        snapshot = temporary / "snapshot"
        snapshot.mkdir()
        csv_path = snapshot / "records.csv"
        offset, previous_id, expected_total = 0, 0, None
        keys, missing, assessment_years = Counter(), Counter(), Counter()
        parameters = {"resource_id": definition["resource_id"], "fields": ",".join(fields),
                      "sort": "_id asc", "limit": page_size, "include_total": "true"}
        with csv_path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=fields)
            writer.writeheader()
            while expected_total is None or offset < expected_total:
                result = fetch("datastore_search", {**parameters, "offset": offset})
                records, total, previous_id = validate_page(result, fields, previous_id, expected_total, page_size)
                expected_total = total
                if len(records) != min(page_size, total - offset):
                    raise ValueError("The city API returned an incomplete page; no snapshot published")
                for row in records:
                    raw_key = row[definition["taxkey_field"]]
                    key = normalize_taxkey(raw_key)
                    if raw_key != key:
                        raise ValueError("Source parcel IDs changed format; review before matching")
                    keys[key] += 1
                    missing.update(field for field in fields if row[field] is None or str(row[field]).strip() == "")
                    if name == "mprop":
                        assessment_years[row["YR_ASSMT"] or "missing"] += 1
                    writer.writerow(row)
                offset += len(records)
                if progress:
                    progress(offset, total)
        final_page = fetch("datastore_search", {**parameters, "offset": 0, "limit": 0})
        records, _, _ = validate_page(final_page, fields, 0, expected_total, 0)
        if records or read_resource(name, fetch) != source:
            raise ValueError("The source catalog changed during download; no snapshot published")
        metadata = {
            **source, "format_version": 1, "snapshot_id": snapshot_id, "complete": True,
            "row_count": offset, "api_reported_rows": expected_total, "page_size": page_size,
            "csv_sha256": file_sha256(csv_path), "retrieval_started_at_utc": started.isoformat(),
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
            "distinct_taxkeys": len(keys), "repeated_taxkey_count": sum(count > 1 for count in keys.values()),
            "missing_by_field": {field: missing[field] for field in fields},
            "assessment_year_counts": dict(assessment_years) if name == "mprop" else None,
            "value_note": "Selected API fields; null and empty text become empty CSV cells. Other text is preserved.",
            "consistency_note": "Ordered pages, exact counts, and catalog checks; API reads are not a transactional snapshot.",
        }
        if definition.get("sales_year") is not None:
            metadata["sales_period_profile"] = profile_sales(csv_path, definition["sales_year"],
                date.fromisoformat(metadata["retrieved_at_utc"][:10]))
        if name == 'conveyances':
            metadata['conveyance_profile'] = profile_conveyances(csv_path,
                date.fromisoformat(metadata['retrieved_at_utc'][:10]))
        write_json(snapshot / "metadata.json", metadata)
        snapshot.rename(directory / snapshot_id)
        write_json(temporary / "latest.json", {"snapshot_id": snapshot_id})
        (temporary / "latest.json").replace(directory / "latest.json")
    return load_snapshot(name, root)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", choices=SOURCES)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_SNAPSHOTS)
    parser.add_argument("--refresh", action="store_true", help="Save a new snapshot; retain earlier ones")
    parser.add_argument("--page-size", type=int, default=5000)
    args = parser.parse_args()
    try:
        path, metadata = download(args.dataset, args.output_dir, args.refresh, page_size=args.page_size,
                                  progress=lambda done, total: print(f"Read {done:,} / {total:,} rows", flush=True))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Could not obtain property data: {error}\n")
    print(f"Verified {metadata['row_count']:,} rows: {path}")
    print(f"Source modified: {metadata['resource_last_modified']}; retrieved: {metadata['retrieved_at_utc']}")
    if metadata.get("sales_period_profile"):
        period = metadata["sales_period_profile"]
        print(f"Observed sale dates: {period['earliest_sale_date']} through {period['latest_sale_date']}; published coverage may be partial or revised")
        print(f"Latest nonfuture date: {period['latest_nonfuture_sale_date']}; future-dated rows excluded downstream: {len(period['future_dated_rows'])}")


if __name__ == "__main__":
    main()
