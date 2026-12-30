"""Exercise monthly scope, streaming failures and publication using invented returns only."""

import copy
import hashlib
import json
import sys
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import import_retr_monthly as monthly
from import_retr import load_import
from test_retr_import import child,raw,xml_report


NOW = datetime(2026,12,29,18,tzinfo=timezone.utc)


def november(documents=('00012345',)):
    root=xml_report(documents)
    for item in root:
        child(item,'County/RecordedDate').text='11-22-2026'
        child(item,'Document/ConveyanceDate').text='10-18-2026'
    return root


class MonthlyImportTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.directory=Path(self.temp.name);self.source=self.directory/'monthly.xml'
        self.output=self.directory/'selected'

    def write(self, root):self.source.write_bytes(raw(root))

    def test_selects_whole_city_returns_with_original_hash_and_reconciled_scope(self):
        root=november(('00012345','00012346'))
        parcel=child(root[0],'Parcels/Parcel')
        parcel.remove(child(parcel,'PropertyUseType'))
        other=copy.deepcopy(parcel)
        child(other,'Municipality').text='291';child(other,'ParcelNumber').text='OTHER-PARCEL'
        child(root[0],'Parcels').append(other)
        child(root[1],'County/CountyCode').text='41'
        self.write(root)
        path,snapshot=monthly.import_monthly(self.source,'202611',self.output,NOW)
        self.assertEqual(load_import(self.output),(path,snapshot))
        self.assertEqual(snapshot['source_xml_sha256'],hashlib.sha256(self.source.read_bytes()).hexdigest())
        self.assertEqual(snapshot['source_size_bytes'],self.source.stat().st_size)
        self.assertEqual(snapshot['source_url'],monthly.SOURCE_URL)
        audit=snapshot['monthly_source_audit']
        self.assertEqual([audit[k] for k in ('statewide_returns','county_40_returns','city_returns','excluded_without_city_parcel')],[2,1,1,1])
        self.assertEqual(snapshot['return_count'],1);self.assertEqual(snapshot['parcel_count'],2)
        self.assertEqual(snapshot['records'][0]['sale_price']['amount'],'210000.25')
        self.assertIn('property use not reported',snapshot['records'][0]['review_flags'])
        self.assertNotIn('PRIVATE',path.read_text())
        self.assertNotIn('sale_price',snapshot['records'][0]['parcels'][1])

    def test_wrong_month_or_truncated_tail_never_replaces_previous_selection(self):
        self.write(november());monthly.import_monthly(self.source,'202611',self.output,NOW)
        pointer=(self.output/'latest.json').read_bytes()
        root=november(('00012345','00012346'));child(root[1],'County/RecordedDate').text='12-01-2026'
        self.write(root)
        with self.assertRaisesRegex(ValueError,'recording date'):
            monthly.import_monthly(self.source,'202611',self.output,NOW)
        self.source.write_bytes(raw(november())[:-12])
        with self.assertRaises(ValueError):monthly.import_monthly(self.source,'202611',self.output,NOW)
        self.assertEqual((self.output/'latest.json').read_bytes(),pointer)
        self.assertEqual(len(list(self.output.glob('*/selected.json'))),1)

    def test_duplicate_noncity_references_are_not_hidden_by_scope_filter(self):
        root=november(('00012345','00012345'))
        for item in root:child(item,'County/CountyCode').text='41'
        self.write(root)
        with self.assertRaisesRegex(ValueError,'Repeated county/document'):
            monthly.import_monthly(self.source,'202611',self.output,NOW)
        self.assertFalse(self.output.exists())

    def test_empty_city_selection_is_distinct_from_empty_or_invalid_source(self):
        root=november();child(root[0],'County/CountyCode').text='41';self.write(root)
        _,snapshot=monthly.import_monthly(self.source,'202611',self.output,NOW)
        self.assertEqual(snapshot['records'],[])
        self.assertEqual(snapshot['monthly_source_audit']['statewide_returns'],1)
        root.clear();self.write(root)
        with self.assertRaisesRegex(ValueError,'no returns'):
            monthly.read_monthly(self.source,'202611',NOW.date())

    def test_unsafe_encoding_dtd_entities_namespace_and_depth_are_rejected(self):
        good=raw(november())
        cases=[good.decode().encode('utf-16'),
               b'<!DOCTYPE Returns>'+good.split(b'?>',1)[1],
               b'<!DOCTYPE Returns [<!ENTITY x "text">]>'+good.split(b'?>',1)[1],
               good.replace(monthly.NAMESPACE.encode(),b'urn:unknown'),
               b'<Returns xmlns="'+monthly.NAMESPACE.encode()+b'"><Return>'+b'<x>'*65+b'</x>'*65+b'</Return></Returns>']
        for data in cases:
            with self.subTest(data=data[:40]):
                self.source.write_bytes(data)
                with self.assertRaises(ValueError):monthly.read_monthly(self.source,'202611',NOW.date())

    def test_streaming_file_return_element_and_count_limits(self):
        self.write(november(('00012345','00012346')))
        for name,value in [('MAX_MONTH_BYTES',30),('MAX_ELEMENTS',5),('MAX_RETURNS',1),('MAX_SELECTED',1)]:
            with self.subTest(limit=name),patch.object(monthly,name,value):
                with self.assertRaises(ValueError):monthly.read_monthly(self.source,'202611',NOW.date())
        data=raw(november()).replace(b'INVENTED PRIVATE PARTY',b'A'*65000)
        self.source.write_bytes(data)
        with patch.object(monthly,'MAX_RETURN_BYTES',1024):
            with self.assertRaisesRegex(ValueError,'streaming limit'):
                monthly.read_monthly(self.source,'202611',NOW.date())

    def test_changed_file_partial_name_and_symlink_are_rejected(self):
        self.write(november())
        original=monthly.BoundedReader.read
        changed=[]
        def change(reader,size=-1):
            result=original(reader,size)
            if result and not changed:
                with self.source.open('ab') as file:file.write(b'\n')
                changed.append(True)
            return result
        with patch.object(monthly.BoundedReader,'read',change):
            with self.assertRaisesRegex(ValueError,'changed while reading'):
                monthly.import_monthly(self.source,'202611',self.output,NOW)
        self.assertFalse(self.output.exists())
        partial=self.source.with_suffix('.crdownload');partial.write_bytes(raw(november()))
        with self.assertRaisesRegex(ValueError,'completed regular'):
            monthly.read_monthly(partial,'202611',NOW.date())
        link=self.directory/'linked.xml'
        try:link.symlink_to(self.source)
        except (OSError,NotImplementedError):return
        with self.assertRaisesRegex(ValueError,'completed regular'):
            monthly.read_monthly(link,'202611',NOW.date())

    def test_explicit_month_validation_keeps_conveyance_separate(self):
        for value in ('202612','202701','202600','202613','2026-11','202611 ',None):
            with self.subTest(value=value),self.assertRaises(ValueError):monthly.recording_month(value,NOW.date())
        self.assertEqual(monthly.recording_month('202611',NOW.date()),'2026-11')
        root=november();child(root[0],'Document/ConveyanceDate').text='12-31-2026';self.write(root)
        rows,_,_,_=monthly.read_monthly(self.source,'202611',NOW.date())
        self.assertEqual(rows[0]['conveyance_date']['state'],'future')
        self.assertIn('future conveyance date',rows[0]['review_flags'])


if __name__ == '__main__':unittest.main()
