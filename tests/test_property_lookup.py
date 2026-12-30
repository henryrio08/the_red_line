"""Check lookup ambiguity, sale retention, and escaped report output using invented facts."""

import csv
import json
import sys
import tempfile
import unittest
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from hmda import file_sha256
from property_lookup import build_report, find_property, number_label, recorded_sales, search_properties
from property_sources import PROPERTY_FIELDS, SALES_FIELDS


class MarkupNode:
    """Small test-only tree for checking accessible document relationships."""

    def __init__(self, tag, attrs):
        self.tag, self.attrs, self.children = tag, dict(attrs), []

    def text(self):
        return ' '.join(' '.join(child if isinstance(child, str) else child.text()
                                 for child in self.children).split())


class ReportMarkup(HTMLParser):
    def __init__(self, markup):
        super().__init__()
        self.root = MarkupNode('document', [])
        self.stack, self.nodes = [self.root], []
        self.feed(markup)

    def handle_starttag(self, tag, attrs):
        node = MarkupNode(tag, attrs)
        self.stack[-1].children.append(node)
        self.nodes.append(node)
        if tag not in {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input',
                       'link', 'meta', 'param', 'source', 'track', 'wbr'}:
            self.stack.append(node)

    def handle_endtag(self, tag):
        for index in range(len(self.stack)-1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                break

    def handle_data(self, text):
        self.stack[-1].children.append(text)

    def with_class(self, name):
        return [node for node in self.nodes if name in node.attrs.get('class', '').split()]


def assert_report_navigation(case, markup):
    """Every document jump and table focus target must reach named evidence."""
    document = ReportMarkup(markup)
    ids = Counter(node.attrs['id'] for node in document.nodes if 'id' in node.attrs)
    case.assertTrue(ids)
    case.assertEqual([key for key, count in ids.items() if count != 1], [])
    fragments = [node.attrs['href'][1:] for node in document.nodes
                 if node.tag == 'a' and node.attrs.get('href', '').startswith('#')]
    case.assertGreater(len(fragments), 1)
    for fragment in fragments:
        case.assertEqual(ids[fragment], 1, 'Broken document jump: #'+fragment)
    regions = document.with_class('table-scroll')
    case.assertTrue(regions)
    for region in regions:
        case.assertEqual(region.attrs.get('role'), 'region')
        case.assertEqual(region.attrs.get('tabindex'), '0')
        label = region.attrs.get('aria-label', '').strip()
        references = region.attrs.get('aria-labelledby', '').split()
        case.assertTrue(label or references, 'Scrollable evidence needs an accessible name')
        for reference in references:
            case.assertEqual(ids[reference], 1)
    return document


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def property_row(key="0012345678"):
    row = dict.fromkeys(PROPERTY_FIELDS, "")
    row.update({"_id": "1", "TAXKEY": key, "HOUSE_NR_LO": "100", "HOUSE_NR_HI": "102",
                "SDIR": "N", "STREET": "EXAMPLE", "STTYPE": "ST", "YR_ASSMT": "2025",
                "C_A_TOTAL": "200000", "BLDG_AREA": "1500", "YR_BUILT": "1920"})
    return row


def sale_row(row_id="1", date="01/02/2024"):
    row = dict.fromkeys(SALES_FIELDS, "")
    row.update({"_id": row_id, "PropertyID": "42", "taxkey": "0012345678", "Sale_date": date,
                "Sale_price": "150000", "PropType": "Residential", "Address": "100 N EXAMPLE ST"})
    return row


class PropertyLookupTests(unittest.TestCase):
    def test_address_search_keeps_ambiguous_parcels_and_full_count(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "properties.csv"
            write_csv(path, PROPERTY_FIELDS, [property_row(), property_row("0012345679")])
            matches, count = search_properties(path, "  n  example ", limit=1)
            self.assertEqual(count, 2)
            self.assertEqual(matches[0]["address"], "100-102 N EXAMPLE ST")
            self.assertEqual(len(matches), 1)
            self.assertEqual(find_property(path, "001-2345-678")["TAXKEY"], "0012345678")
            with self.assertRaises(ValueError):
                find_property(path, "9999999999")

    def test_duplicate_property_key_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "properties.csv"
            write_csv(path, PROPERTY_FIELDS, [property_row(), property_row()])
            with self.assertRaises(ValueError):
                find_property(path, "0012345678")

    def test_repeated_sales_are_retained_and_sorted_without_using_property_id_as_event_id(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sales.csv"
            write_csv(path, SALES_FIELDS, [sale_row(), sale_row("2", "12/01/2024")])
            self.assertEqual([row["_id"] for row in recorded_sales(path, "0012345678")], ["2", "1"])
            write_csv(path, SALES_FIELDS, [sale_row("1", "01/01/2025")])
            with self.assertRaises(ValueError):
                recorded_sales(path, "0012345678")

    def test_number_labels_do_not_turn_missing_area_into_measured_zero(self):
        self.assertEqual(number_label(""), "Not recorded")
        self.assertEqual(number_label("0", zero_missing=True), "Not established (source: 0)")
        self.assertEqual(number_label("0"), "0")
        self.assertEqual(number_label("150000.25", money=True), "$150,000.25")
        for value in ("NaN", "Infinity", "-1", "unknown"):
            self.assertIn("Not established", number_label(value))

    def test_report_escapes_sources_preserves_year_and_records_exact_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            properties, sales = root / "properties.csv", root / "sales.csv"
            row = property_row()
            row["STREET"] = '<script>alert("x")</script>'
            write_csv(properties, PROPERTY_FIELDS, [row])
            write_csv(sales, SALES_FIELDS, [])
            def snapshot(name, unused):
                return (properties if name == "mprop" else sales), {
                    "snapshot_id": "invented-" + name, "resource_last_modified": "2026-12-01",
                    "retrieved_at_utc": "2026-12-23T10:00:00+00:00", "csv_sha256": file_sha256(properties if name == "mprop" else sales),
                }
            with patch("property_lookup.load_snapshot", side_effect=snapshot):
                report, audit = build_report("0012345678", root, root / "reports", root / "history")
            markup = report.read_text()
            metadata = json.loads(audit.read_text())
            self.assertNotIn('<script>alert("x")</script>', markup)
            self.assertIn("&lt;script&gt;", markup)
            self.assertIn("Recorded assessment · 2025", markup)
            self.assertIn("No nonfuture matching rows", markup)
            self.assertEqual(metadata["report_sha256"], file_sha256(report))
            self.assertEqual(metadata["property"]["TAXKEY"], "0012345678")
            self.assertEqual(metadata["sales"], [])
            self.assertEqual(metadata["neighborhood_history"]["status"], "not_prepared")
            self.assertIn("Neighborhood history", markup)
            self.assertIn("City-wide Milwaukee history", markup)
            self.assertIn("uwm.edu/marchonmilwaukee/keyterms/open-housing/", markup)
            self.assertEqual(metadata["comparison_homes"]["status"], "subject_unsupported")
            self.assertIn("Comparison homes · 2024 sales", markup)
            assert_report_navigation(self, markup)

    def test_report_includes_a_selected_comparison_and_full_audit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            properties, sales = root / "properties.csv", root / "sales.csv"
            subject = property_row()
            subject.update({"C_A_CLASS":"1","NR_UNITS":"1","YR_ASSMT":"2026","BLDG_AREA":"1000",
                            "LOT_AREA":"5000","YR_BUILT":"1950","BEDROOMS":"3","BATHS":"1","POWDER_ROOMS":"0"})
            candidate = {**subject,"_id":"2","TAXKEY":"0012345679","STREET":"COMPARISON","BLDG_AREA":"1100"}
            sale = {**sale_row(),"taxkey":"0012345679","Units":"1","SoldAsVacantLand":"N"}
            write_csv(properties,PROPERTY_FIELDS,[subject,candidate])
            write_csv(sales,SALES_FIELDS,[sale])
            def snapshot(name, unused):
                path = properties if name == "mprop" else sales
                return path,{"snapshot_id":"invented-"+name,"resource_last_modified":"2026-12-01",
                             "retrieved_at_utc":"2026-12-23T10:00:00+00:00","csv_sha256":file_sha256(path)}
            with patch("property_lookup.load_snapshot",side_effect=snapshot):
                report,audit = build_report("0012345678",root,root/'reports',root/'history')
            metadata = json.loads(audit.read_text())
            comparison = metadata['comparison_homes']
            self.assertEqual(comparison['status'],'matches')
            self.assertEqual(comparison['candidate_pool'][0]['taxkey'],'0012345679')
            self.assertIn('100-102 N COMPARISON ST',report.read_text())
            self.assertIn('+100 sq ft',report.read_text())
            self.assertEqual(comparison['inputs']['sales_csv_sha256'],file_sha256(sales))
            self.assertEqual(metadata['report_sha256'],file_sha256(report))
            document = assert_report_navigation(self, report.read_text())
            self.assertEqual(len(document.with_class('comparison-card')), 1)

    def test_new_year_report_keeps_periods_separate_and_excludes_future_events(self):
        from sales_periods import sales_definition
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);properties=root/'properties.csv';sales=root/'sales.csv'
            write_csv(properties,PROPERTY_FIELDS,[property_row()])
            rows=[]
            for row_id,sold in [('1','01/02/2026'),('2','12/30/2026')]:
                row=sale_row(row_id,sold);row.pop('SoldAsVacantLand');row['SoldasVacantFlag']='0';rows.append(row)
            write_csv(sales,sales_definition(2026)['fields'],rows)
            output=root/'reports';output.mkdir()
            baseline=output/'property_0012345678.html';baseline.write_text('existing 2024 report')
            loaded=[]
            def snapshot(name,unused):
                loaded.append(name)
                path=properties if name=='mprop' else sales
                return path,{'snapshot_id':name,'resource_last_modified':'2026-12-04',
                             'retrieved_at_utc':'2026-12-23T10:00:00+00:00','csv_sha256':file_sha256(path)}
            with patch('property_lookup.load_snapshot',side_effect=snapshot):
                report,audit=build_report('0012345678',root,output,root/'history',sales_year=2026)
            data=json.loads(audit.read_text());markup=report.read_text()
            self.assertEqual(loaded,['mprop','sales_2026'])
            self.assertEqual(report.name,'property_0012345678_sales_2026.html')
            self.assertEqual(baseline.read_text(),'existing 2024 report')
            self.assertEqual(data['format_version'],2)
            self.assertEqual([row['_id'] for row in data['sales']],['1'])
            self.assertEqual(data['sales_period']['future_dated_rows'][0]['api_row_id'],'2')
            self.assertEqual(data['sales_period']['reporting_year'],2026)
            self.assertEqual(data['comparison_homes']['as_of_date'],'2026-12-23')
            self.assertIn('sales_2026',data['sources']);self.assertNotIn('sales_2024',data['sources'])
            self.assertNotIn('2024',markup)
            self.assertIn('Current-year published file; coverage may be partial.',markup)
            self.assertEqual(data['comparison_review']['sales_year'],2026)
            self.assertEqual(data['comparison_review']['inputs'],data['comparison_homes']['inputs'])
            self.assertIn('Future-dated source rows: 1',markup)
            self.assertIn('Comparison homes · 2026 sales',markup)
            self.assertEqual(data['report_sha256'],file_sha256(report))

    def test_missing_selected_year_never_falls_back_and_preserves_report(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);properties=root/'properties.csv'
            write_csv(properties,PROPERTY_FIELDS,[property_row()])
            output=root/'reports';output.mkdir();existing=output/'property_0012345678_sales_2025.html'
            existing.write_text('previous report')
            def snapshot(name,unused):
                if name!='mprop': raise ValueError('missing '+name)
                return properties,{}
            with patch('property_lookup.load_snapshot',side_effect=snapshot) as loader:
                with self.assertRaisesRegex(ValueError,'sales_2025'):
                    build_report('0012345678',root,output,root/'history',sales_year=2025)
                self.assertEqual([call.args[0] for call in loader.call_args_list],['mprop','sales_2025'])
            self.assertEqual(existing.read_text(),'previous report')

    def test_review_keeps_geometry_provenance_and_corrupt_cache_preserves_report(self):
        from history_sources import download_parcel
        from test_history_sources import collection, parcel_feature
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);properties=root/'properties.csv';sales=root/'sales.csv';history=root/'history'
            write_csv(properties,PROPERTY_FIELDS,[property_row()]);write_csv(sales,SALES_FIELDS,[])
            def snapshot(name,unused):
                path=properties if name=='mprop' else sales
                return path,{'snapshot_id':name,'resource_last_modified':'2026-12-01',
                             'retrieved_at_utc':'2026-12-23T10:00:00+00:00','csv_sha256':file_sha256(path)}
            _, geometry_meta=download_parcel('0012345678',history,fetch=lambda url:
                {'objectIds':[10]} if 'returnIdsOnly' in url else collection(parcel_feature()))
            with patch('property_lookup.load_snapshot',side_effect=snapshot):
                report,audit=build_report('0012345678',root,root/'reports',history)
                data=json.loads(audit.read_text());review=data['comparison_review']
                self.assertEqual(review['subject_location']['source']['sha256'],geometry_meta['sha256'])
                self.assertEqual(review['subject_condition_status'],'not_established')
                self.assertEqual(review['candidates'],[])
                self.assertIn('Location and condition review',report.read_text())
                before=(report.read_bytes(),audit.read_bytes())
                geometry=history/'parcels'/'0012345678'/geometry_meta['snapshot_id']/'geometry.geojson'
                geometry.write_text('{}')
                with self.assertRaises(ValueError):
                    build_report('0012345678',root,root/'reports',history)
                self.assertEqual((report.read_bytes(),audit.read_bytes()),before)


if __name__ == "__main__":
    unittest.main()
