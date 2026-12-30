"""Check the observed public export contract using invented records, never real parties."""

import copy
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from import_retr import (MAX_BYTES, NAMESPACE, import_export, load_import, parse_export,
                         select_records, source_amount, source_date)


def xml_report(documents=('00012345',)):
    root = ET.Element('{'+NAMESPACE+'}Returns')
    def put(parent,name,value):
        child = ET.SubElement(parent,'{'+NAMESPACE+'}'+name); child.text=value; return child
    for document in documents:
        item = put(root,'Return',None)
        county = put(item,'County',None)
        for name,value in [('CountyCode','40'),('DocumentNumber',document),('RecordedDate','12-22-2026')]:put(county,name,value)
        doc = put(item,'Document',None)
        for name,value in [('DocumentType','WARRANTY'),('ConveyanceType','SALE'),('ConveyanceDate','12-18-2026'),
                           ('GrantorGranteeRelationship','NONE'),('Ownership','FULL'),('RightsRetained','NONE')]:put(doc,name,value)
        parcel = put(put(item,'Parcels',None),'Parcel',None)
        for name,value in [('Municipality','251'),('ParcelNumber','001-2345-678'),('PhysicalPropertyAddress','100 N EXAMPLE ST'),
                           ('PartOfParcelTransferred','ALL'),('PropertyType','BUILDIMPROVE'),('PropertyUseType','SINGLE'),('UnitCount','1')]:put(parcel,name,value)
        fee = put(item,'Fee',None)
        for name,value in [('SalePrice','210000.25'),('EstimatedValue','250000.00')]:put(fee,name,value)
        put(item,'Grantors','INVENTED PRIVATE PARTY')
        put(item,'TaxBill','INVENTED PRIVATE MAILING ADDRESS')
    return root


def child(root,path):
    return root.find('/'.join('{'+NAMESPACE+'}'+part for part in path.split('/')))


def raw(root):return ET.tostring(root,encoding='utf-8',xml_declaration=True)


class RETRImportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name); self.source = self.root/'report.xml'

    def test_observed_shape_keeps_raw_ids_and_distinct_price_fields_without_names(self):
        rows = parse_export(raw(xml_report()),date(2026,12,29))
        row = rows[0]
        self.assertEqual(row['document_number'],'00012345')
        self.assertEqual(row['parcels'][0]['taxkey'],'0012345678')
        self.assertEqual(row['sale_price']['amount'],'210000.25')
        self.assertEqual(row['estimated_value']['amount'],'250000.00')
        self.assertEqual(row['conveyance_date']['value'],'2026-12-18')
        self.assertEqual(row['recorded_date']['value'],'2026-12-22')
        self.assertEqual(row['review_flags'],[])
        self.assertNotIn('PRIVATE',json.dumps(rows))
        self.assertNotIn('TaxBill',json.dumps(rows))

    def test_optional_property_use_is_preserved_as_unknown_but_repeats_are_rejected(self):
        root=xml_report();parcel=child(root,'Return/Parcels/Parcel')
        parcel.remove(child(parcel,'PropertyUseType'))
        row=parse_export(raw(root),date(2026,12,29))[0]
        self.assertEqual(row['parcels'][0]['property_use_type'],'')
        self.assertEqual(row['sale_price']['amount'],'210000.25')
        self.assertIn('property use not reported',row['review_flags'])
        for _ in range(2):ET.SubElement(parcel,'{'+NAMESPACE+'}PropertyUseType').text='SINGLE'
        with self.assertRaisesRegex(ValueError,'PropertyUseType'):
            parse_export(raw(root),date(2026,12,29))

    def test_amounts_preserve_zero_missing_and_invalid_without_estimated_value_fallback(self):
        for value,state,amount in [('', 'missing',None),('0','zero','0.00'),('0.01','positive','0.01'),
                                   ('NaN','invalid',None),('-1','invalid',None),('1,000','invalid',None),
                                   ('1e5','invalid',None),('12.345','invalid',None)]:
            with self.subTest(value=value):
                parsed=source_amount(value);self.assertEqual((parsed['state'],parsed['amount']),(state,amount))
        root=xml_report();child(root,'Return/Fee/SalePrice').text=''
        row=parse_export(raw(root),date(2026,12,29))[0]
        self.assertIsNone(row['sale_price']['amount'])
        self.assertEqual(row['estimated_value']['amount'],'250000.00')

    def test_dates_and_review_flags_preserve_non_market_conditions(self):
        for value,state in [('', 'missing'),('02-30-2026','invalid'),('2026-12-18','invalid'),
                            ('12-29-2026','accepted'),('12-30-2026','future')]:
            self.assertEqual(source_date(value,date(2026,12,29))['state'],state)
        root=xml_report();child(root,'Return/Document/ConveyanceType').text='GIFT'
        child(root,'Return/Document/Ownership').text='PARTIAL'
        child(root,'Return/Document/GrantorGranteeRelationship').text='FAMILY'
        ET.SubElement(child(root,'Return/Fee'),'{'+NAMESPACE+'}Exemption').text='2'
        row=parse_export(raw(root),date(2026,12,29))[0]
        self.assertIn('ConveyanceType: GIFT',row['review_flags'])
        self.assertIn('Ownership: PARTIAL',row['review_flags'])
        self.assertIn('fee exemption: 2',row['review_flags'])
        child(root,'Return/County/RecordedDate').text='12-17-2026'
        self.assertIn('recording date precedes conveyance date',parse_export(raw(root),date(2026,12,29))[0]['review_flags'])

    def test_multiple_parcels_keep_one_whole_return_price_and_all_scope(self):
        root=xml_report();parcels=child(root,'Return/Parcels');other=copy.deepcopy(parcels[0])
        child(other,'ParcelNumber').text='OTHER-COUNTY-FORMAT';child(other,'Municipality').text='291'
        parcels.append(other)
        row=parse_export(raw(root),date(2026,12,29))[0]
        self.assertEqual(len(row['parcels']),2)
        self.assertIsNone(row['parcels'][1]['taxkey'])
        self.assertNotIn('sale_price',row['parcels'][0])
        self.assertIn('multiple parcels; whole-return price only',row['review_flags'])
        self.assertIn('includes parcels outside City of Milwaukee scope',row['review_flags'])
        rows,count=select_records({'records':[row]},'0012345678')
        self.assertEqual(count,1);self.assertEqual(len(rows[0]['parcels']),2)

    def test_duplicate_documents_fields_and_parcels_fail_instead_of_silent_merges(self):
        for kind in ('document','field','parcel','missing','bad_key'):
            root=xml_report(('00012345','00012345')) if kind=='document' else xml_report()
            if kind=='field':child(root,'Return/Fee').append(copy.deepcopy(child(root,'Return/Fee/SalePrice')))
            if kind=='parcel':child(root,'Return/Parcels').append(copy.deepcopy(child(root,'Return/Parcels/Parcel')))
            if kind=='missing':child(root,'Return/Fee').remove(child(root,'Return/Fee/SalePrice'))
            if kind=='bad_key':child(root,'Return/Parcels/Parcel/ParcelNumber').text='123'
            with self.subTest(kind=kind),self.assertRaises(ValueError):parse_export(raw(root),date(2026,12,29))

    def test_unsupported_xml_entities_size_and_namespace_are_rejected(self):
        for value in (b'',b'<Returns/>',b'<html>login</html>',b'not XML',b'\xff',b' '* (MAX_BYTES+1),
                      b'<!DOCTYPE Returns [<!ENTITY x "value">]><Returns/>',
                      raw(xml_report()).replace(NAMESPACE.encode(),b'https://other.example/schema')):
            with self.assertRaises(ValueError):parse_export(value,date(2026,12,29))

    def test_import_versions_checksums_and_failed_import_preserve_pointer_and_source(self):
        content=raw(xml_report());self.source.write_bytes(content)
        folder=self.root/'selected'
        before,one=import_export(self.source,folder,'One invented return')
        after,two=import_export(self.source,folder,'Same invented selection')
        self.assertNotEqual(before,after);self.assertEqual(self.source.read_bytes(),content)
        self.assertEqual(load_import(folder)[1],two)
        self.assertEqual(two['return_count'],1);self.assertEqual(two['parcel_count'],1)
        self.assertEqual(sum(two['price_states'].values()),two['return_count'])
        self.assertIn('not an automatic',two['scope_note'])
        pointer=(folder/'latest.json').read_bytes()
        self.source.write_bytes(b'not xml')
        with self.assertRaises(ValueError):import_export(self.source,folder)
        self.assertEqual((folder/'latest.json').read_bytes(),pointer)
        self.assertTrue(before.is_file())
        after.write_bytes(after.read_bytes()+b'changed')
        with self.assertRaisesRegex(ValueError,'audit'):load_import(folder)

    def test_input_pointer_collision_and_invalid_paths_are_rejected(self):
        self.source.write_bytes(raw(xml_report()))
        folder=self.root/'selected';import_export(self.source,folder)
        (folder/'latest.json').write_text('{"snapshot_id":"../outside"}')
        with self.assertRaisesRegex(ValueError,'pointer'):load_import(folder)
        (folder/'latest.json').write_bytes(raw(xml_report()))
        with self.assertRaises(ValueError):import_export(folder/'latest.json',folder)
        for scope in ('','x'*501,123):
            with self.assertRaises(ValueError):import_export(self.source,folder,scope)

    def test_filter_is_bounded_keeps_unknown_codes_and_excludes_unusable_dates(self):
        root=xml_report(tuple(f'{i:08d}' for i in range(25)))
        child(root,'Return/Document/DocumentType').text='UNREVIEWED'
        rows=parse_export(raw(root),date(2026,12,29));snapshot={'records':rows}
        self.assertEqual(rows[0]['document_codes']['DocumentType'],'UNREVIEWED')
        found,count=select_records(snapshot);self.assertEqual((len(found),count),(20,25))
        self.assertEqual(select_records(snapshot,'exAMPle')[1],25)
        self.assertEqual(select_records(snapshot,'00000007')[1],1)
        self.assertEqual(select_records(snapshot,'no match'),([],0))
        rows[0]['conveyance_date']['state']='future'
        rows[1]['recorded_date']['state']='invalid'
        self.assertEqual(select_records(snapshot)[1],23)
        for query,limit in [(123,20),('x'*101,20),('',True),('',101)]:
            with self.assertRaises(ValueError):select_records(snapshot,query,limit)


if __name__ == '__main__':unittest.main()
