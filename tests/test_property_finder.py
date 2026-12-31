"""Invented public label fields and matching; no geocoding or private party data."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from property_finder import PropertyLabelCache, address_tokens, address_matches, parcel_keys, read_labels
from property_lookup import search_properties
from hmda import file_sha256
from property_sources import PROPERTY_FIELDS
from test_property_lookup import property_row, write_csv

class PropertyFinderTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/'records.csv'
        self.row=property_row();self.row.update(HOUSE_NR_LO='10376',HOUSE_NR_HI='',SDIR='W',STREET='VILLA',STTYPE='AV')
        write_csv(self.path,PROPERTY_FIELDS,[self.row])
    def meta(self):return {'csv_sha256':file_sha256(self.path)}
    def test_written_abbreviated_and_omitted_words_find_same_record(self):
        for query in ('10376 West Villa Avenue','10376 Villa','villa ave','W. Villa Av.','Villa','10376 W VIL','illa'):
            matches,count=search_properties(self.path,query)
            self.assertEqual(count,1,query);self.assertEqual(matches[0]['address'],'10376 W VILLA AV')
        self.assertEqual(search_properties(self.path,'Villa 10376')[1],0)
    def test_exact_parcel_keys_preserve_zeroes_and_grouping(self):
        for query in ('0012345678','001-2345-678'):
            self.assertEqual(search_properties(self.path,query)[0][0]['taxkey'],'0012345678')
        self.assertEqual(search_properties(self.path,'9999999999')[1],0)
    def test_invalid_searches_fail_and_ambiguity_is_not_auto_selected(self):
        for query in ('---','a','  ',None):
            with self.assertRaises(ValueError):search_properties(self.path,query)
        write_csv(self.path,PROPERTY_FIELDS,[self.row,{**self.row,'TAXKEY':'0012345679'}])
        matches,count=search_properties(self.path,'10376 Villa',limit=1)
        self.assertEqual((len(matches),count),(1,2))
    def test_label_batches_reject_invalid_duplicate_or_large_identifiers(self):
        self.assertEqual(parcel_keys(['001-2345-678']),['0012345678'])
        for values in ('0012345678',['bad'],['0012345678','001-2345-678'],['0012345678']*501,[True]):
            with self.assertRaises(ValueError):parcel_keys(values)
    def test_labels_distinguish_found_missing_and_duplicate_records(self):
        labels=read_labels(self.path,['0012345678','9999999999'])
        self.assertEqual(labels['0012345678']['record_state'],'found')
        self.assertEqual(labels['9999999999']['record_state'],'missing')
        write_csv(self.path,PROPERTY_FIELDS,[self.row,self.row])
        value=read_labels(self.path,['0012345678'])['0012345678']
        self.assertEqual((value['record_state'],value['record_count'],value['address']),('ambiguous',2,''))
    def test_cache_reuses_checked_labels_and_invalidates_on_new_source(self):
        cache=PropertyLabelCache();metadata=self.meta()
        first=cache.labels(self.path,metadata,['0012345678']);first[0]['address']='modified client copy'
        with patch('property_finder.read_labels',side_effect=AssertionError('unneeded scan')):
            self.assertEqual(cache.labels(self.path,metadata,['0012345678'])[0]['address'],'10376 W VILLA AV')
        self.row['STREET']='OTHER';write_csv(self.path,PROPERTY_FIELDS,[self.row])
        result=cache.labels(self.path,self.meta(),['0012345678'])
        self.assertEqual(result[0]['address'],'10376 W OTHER AV')
    def test_changed_input_preserves_previous_cache_and_only_label_fields_are_returned(self):
        cache=PropertyLabelCache();cache.labels(self.path,self.meta(),['0012345678'])
        before=copy.deepcopy(cache.cache)
        with patch('property_finder.file_sha256',return_value='changed'):
            with self.assertRaises(ValueError):cache.labels(self.path,self.meta(),['9999999999'])
        self.assertEqual(cache.cache,before)
        self.assertEqual(set(next(iter(cache.cache.values()))),{'taxkey','address','assessment_year','record_state','record_count'})
    def test_cache_remains_bounded_across_many_requested_labels(self):
        cache=PropertyLabelCache();metadata=self.meta()
        for start in range(0,2500,500):cache.labels(self.path,metadata,[str(i).zfill(10) for i in range(start,start+500)])
        self.assertEqual(len(cache.cache),2000)

    @unittest.skipUnless(__import__('shutil').which('node'),'Node is optional for property browsing checks')
    def test_browser_labels_filter_preview_and_select_without_replacing_notes(self):
        import subprocess
        result=subprocess.run(['node',str(Path(__file__).with_name('check_property_picker.cjs'))],capture_output=True,text=True,check=True)
        self.assertIn('property picker checks passed',result.stdout)
