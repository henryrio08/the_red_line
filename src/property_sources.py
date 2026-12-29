"""Explicit public-data contracts for the first City of Milwaukee property view."""

import json
import re
import ssl
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import certifi


API_ROOT = "https://data.milwaukee.gov/api/3/action/"
PROPERTY_FIELDS = (
    "_id", "TAXKEY", "YR_ASSMT", "HOUSE_NR_LO", "HOUSE_NR_HI", "HOUSE_NR_SFX",
    "SDIR", "STREET", "STTYPE", "C_A_CLASS", "C_A_LAND", "C_A_IMPRV", "C_A_TOTAL",
    "BLDG_AREA", "YR_BUILT", "NR_UNITS", "BEDROOMS", "BATHS", "POWDER_ROOMS", "LOT_AREA",
)
SALES_FIELDS = (
    "_id", "PropertyID", "taxkey", "Address", "PropType", "Style", "Year_Built",
    "FinishedSqft", "SoldAsVacantLand", "Units", "Bdrms", "Fbath", "Hbath",
    "Lotsize", "Sale_date", "Sale_price",
)
NEWER_SALES_FIELDS = tuple("SoldasVacantFlag" if field == "SoldAsVacantLand" else field for field in SALES_FIELDS)
SUPPORTED_SALES_YEARS = (2024, 2025, 2026)
CONVEYANCE_FIELDS = (
    "_id", "TAXKEY", "HOUSE_NR_LO", "HOUSE_NR_HI", "HOUSE_NR_SFX", "SDIR", "STREET", "STTYPE",
    "CONVEY_DATE", "CONVEY_TYPE",
)
SOURCES = {
    "mprop": {
        "package": "mprop", "resource_id": "0a2c7f31-cd15-4151-8222-09dd57d5f16d",
        "fields": PROPERTY_FIELDS, "taxkey_field": "TAXKEY", "frequency": "Daily (catalog label)",
    },
    "conveyances": {
        "package": "mprop", "resource_id": "0a2c7f31-cd15-4151-8222-09dd57d5f16d",
        "fields": CONVEYANCE_FIELDS, "taxkey_field": "TAXKEY", "frequency": "Daily (catalog label)",
    },
    "sales_2024": {
        "package": "property-sales-data", "resource_id": "01651dab-2be7-40c6-a9d6-31254fe02e29",
        "fields": SALES_FIELDS, "taxkey_field": "taxkey", "frequency": "Yearly (catalog label)",
        "sales_year": 2024, "vacant_field": "SoldAsVacantLand", "vacant_codes": {"N": "N", "Y": "Y"},
    },
    "sales_2025": {
        "package": "property-sales-data", "resource_id": "1f2dbf65-3ff9-49a2-a9ef-eb0b6c503017",
        "fields": NEWER_SALES_FIELDS, "taxkey_field": "taxkey", "frequency": "Yearly (catalog label)",
        "sales_year": 2025, "vacant_field": "SoldasVacantFlag", "vacant_codes": {"0": "N", "1": "Y"},
    },
    "sales_2026": {
        "package": "property-sales-data", "resource_id": "f4b2cf5c-8a7d-4299-bc3b-b2d976c80fc5",
        "fields": NEWER_SALES_FIELDS, "taxkey_field": "taxkey", "frequency": "Yearly (catalog label)",
        "sales_year": 2026, "vacant_field": "SoldasVacantFlag", "vacant_codes": {"0": "N", "1": "Y"},
    },
}


def fetch_action(action, parameters):
    """Read a public CKAN action with verified HTTPS; never interpret failure as no rows."""
    if action not in {"package_show", "datastore_search"}:
        raise ValueError("Unsupported public property-data action")
    request = Request(API_ROOT + action + "?" + urlencode(parameters), headers={
        "User-Agent": "TheRedLine/0.1 educational research", "Accept": "application/json",
    })
    context = ssl.create_default_context(cafile=certifi.where())
    with urlopen(request, context=context, timeout=45) as response:
        payload = json.load(response)
    if not isinstance(payload, dict) or payload.get("success") is not True or not isinstance(payload.get("result"), dict):
        raise ValueError("The city public API did not return a successful data object")
    return payload["result"]


def read_resource(name, fetch=fetch_action):
    """Check the pinned resource and reuse terms; return provenance for this acquisition."""
    definition = SOURCES[name]
    package = fetch("package_show", {"id": definition["package"]})
    matches = [resource for resource in package.get("resources", [])
               if resource.get("id") == definition["resource_id"]]
    if len(matches) != 1:
        raise ValueError(f"The catalog does not identify exactly one {name} resource")
    resource = matches[0]
    if definition.get("sales_year") is not None and str(resource.get("name", "")).strip() != str(definition["sales_year"]):
        raise ValueError("The pinned sales resource no longer matches its reporting-year label")
    if (resource.get("datastore_active") is not True
            or resource.get("datastore_contains_all_records_of_source_file") is not True):
        raise ValueError("The public datastore is not marked as a complete source-file copy")
    if package.get("license_id") != "cc-by":
        raise ValueError("The catalog's reuse terms changed; review them before downloading")
    if not isinstance(resource.get("last_modified"), str) or not resource["last_modified"]:
        raise ValueError("The catalog is missing its resource modification timestamp")
    return {
        "dataset": name, "publisher": "City of Milwaukee", "coverage": "City of Milwaukee only",
        "package": definition["package"], "resource_id": definition["resource_id"],
        "catalog_url": "https://data.milwaukee.gov/dataset/" + definition["package"],
        "catalog_api_url": API_ROOT + "package_show?" + urlencode({"id": definition["package"]}),
        "resource_url": resource.get("url"), "resource_last_modified": resource["last_modified"],
        "catalog_last_modified": package.get("metadata_modified"), "source_size_bytes": resource.get("size"),
        "license_id": package["license_id"], "license_title": package.get("license_title"),
        "license_url": package.get("license_url"), "catalog_update_frequency": definition["frequency"],
        "source_title": package.get("title"), "fields": list(definition["fields"]),
        "sales_year": definition.get("sales_year"),
    }


def normalize_taxkey(value):
    """Keep ten digits as text; also accept the city's common 3-4-3 display grouping."""
    if not isinstance(value, str):
        raise ValueError("A parcel taxkey must be text")
    value = value.strip()
    if not re.fullmatch(r"(?:[0-9]{10}|[0-9]{3}-[0-9]{4}-[0-9]{3})", value):
        raise ValueError("Expected a ten-digit City of Milwaukee taxkey")
    return value.replace("-", "")


def site_address(row):
    """Preserve address ranges and suffixes instead of guessing a single unit address."""
    low = (row.get("HOUSE_NR_LO") or "").strip()
    high = (row.get("HOUSE_NR_HI") or "").strip()
    number = f"{low}-{high}" if low and high and high != low else low or high
    parts = [number, row.get("HOUSE_NR_SFX"), row.get("SDIR"), row.get("STREET"), row.get("STTYPE")]
    return " ".join(" ".join((part or "").split()) for part in parts if part and part.strip()) or None
