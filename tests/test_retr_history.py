"""Check overlap, conflicts and frozen history using invented state observations."""

import copy
import sys
import tempfile
import unittest
from datetime import datetime,timezone,date,timedelta
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from import_retr import parse_export
from retr_history import history_records,merge_observations,save_history,load_history,record_signature
from test_retr_import import raw,xml_report


NOW=datetime(2026,12,29,20,tzinfo=timezone.utc)


def batch(digest='a',documents=('00012345',)):
    return ({'source_xml_sha256':digest,'source_size_bytes':100,'acquisition':'invented local XML'},
            parse_export(raw(xml_report(documents)),date(2026,12,29)))


class RETRHistoryTests(unittest.TestCase):
    def test_overlapping_partial_exports_accumulate_and_duplicates_do_not_create_events(self):
        first,_=merge_observations(None,[batch()],NOW)
        second,changed=merge_observations(first,[batch('b',('00012345','00012346'))],NOW+timedelta(seconds=1))
        self.assertTrue(changed);self.assertEqual(second['return_group_count'],2)
        self.assertEqual(second['observation_count'],2)
        self.assertEqual(second['change_counts'],{'new_groups':1,'new_variants':0,'same_observations':1,'new_sources':1})
        third,changed=merge_observations(second,[batch('b')],NOW+timedelta(seconds=2))
        self.assertFalse(changed);self.assertEqual(third['source_count'],2)
        self.assertEqual(len(first['groups']),1)
        partial,_=merge_observations(second,[batch('c',('00012346',))],NOW+timedelta(seconds=3))
        self.assertEqual(partial['return_group_count'],2)

    def test_conflicting_values_are_retained_without_a_newest_file_winner(self):
        one,_=merge_observations(None,[batch()],NOW)
        source,rows=batch('b');rows[0]['sale_price']={'raw':'200000','amount':'200000.00','state':'positive'}
        two,_=merge_observations(one,[(source,rows)],NOW+timedelta(seconds=1))
        self.assertEqual((two['return_group_count'],two['observation_count'],two['unresolved_groups']),(1,2,1))
        self.assertEqual(two['change_counts']['new_variants'],1)
        rows=history_records(two)
        self.assertEqual({r['sale_price']['amount'] for r in rows},{'210000.25','200000.00'})
        self.assertTrue(all('unresolved source versions; no current version selected' in r['review_flags'] for r in rows))
        replay,_=merge_observations(two,[batch('c')],NOW+timedelta(seconds=2))
        self.assertEqual(replay['unresolved_groups'],1)

    def test_cutoff_changes_do_not_create_versions_or_modify_an_older_snapshot(self):
        source,rows=batch();rows[0]['conveyance_date']={'raw':'12-30-2026','value':'2026-12-30','state':'future'}
        rows[0]['recorded_date']={'raw':'12-30-2026','value':'2026-12-30','state':'future'}
        one,_=merge_observations(None,[(source,rows)],NOW)
        two,changed=merge_observations(one,[],NOW+timedelta(days=1))
        self.assertTrue(changed);self.assertEqual(two['observation_count'],1)
        self.assertEqual(history_records(one)[0]['conveyance_date']['state'],'future')
        self.assertEqual(history_records(two)[0]['conveyance_date']['state'],'accepted')
        self.assertEqual(two['change_counts']['new_variants'],0)

    def test_parcel_order_and_derived_labels_are_not_new_source_versions(self):
        row=batch()[1][0];second=copy.deepcopy(row['parcels'][0]);second['raw_parcel_number']='001-2345-679'
        row['parcels'].append(second)
        other=copy.deepcopy(row);other['parcels'].reverse();other['review_flags']=['derived label']
        other['conveyance_date']['state']='future'
        self.assertEqual(record_signature(row),record_signature(other))
        other['recorded_date']['raw']='12-23-2026'
        self.assertNotEqual(record_signature(row),record_signature(other))

    def test_immutable_history_and_invalid_pointer_or_corruption_are_detected(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);history,_=merge_observations(None,[batch()],NOW)
            first=save_history(history,root)
            self.assertEqual(load_history(root)[1],history)
            newer,_=merge_observations(history,[batch('b',('00012346',))],NOW+timedelta(seconds=1))
            path=save_history(newer,root)
            self.assertTrue(first.is_file());path.write_bytes(path.read_bytes()+b'changed')
            with self.assertRaisesRegex(ValueError,'audit'):load_history(root)
            (root/'automatic/latest.json').write_text('{"snapshot_id":"../other"}')
            with self.assertRaisesRegex(ValueError,'pointer'):load_history(root)


if __name__=='__main__':unittest.main()
