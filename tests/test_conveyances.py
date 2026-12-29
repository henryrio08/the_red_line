"""Use invented transfer records to check dates, parcel identity and immutable audits."""

import csv
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from conveyances import conveyance_date, profile_conveyances, watch_rows
from download_properties import download, load_snapshot
from property_sources import CONVEYANCE_FIELDS
from snapshot_changes import compare_snapshots
from test_property_sources import catalog


def transfer(row_id=1, key='0012345678', when='2026-12-01 00:00:00', kind='WD'):
    row = dict.fromkeys(CONVEYANCE_FIELDS, '')
    row.update(_id=row_id,TAXKEY=key,CONVEY_DATE=when,CONVEY_TYPE=kind,HOUSE_NR_LO='100',STREET='EXAMPLE')
    return row


class TransferAPI:
    def __init__(self):
        self.rows = [transfer()]

    def __call__(self, action, parameters):
        if action == 'package_show':
            return catalog()
        fields = parameters['fields'].split(',')
        return {'records':self.rows[parameters['offset']:parameters['offset']+parameters['limit']],
                'fields':[{'id':field,'type':'int' if field == '_id' else 'text'} for field in fields],
                'total':len(self.rows),'total_was_estimated':False}


class ConveyanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def write(self, rows):
        path = self.root/'records.csv'
        with path.open('w', encoding='utf-8', newline='') as file:
            writer = csv.DictWriter(file,fieldnames=CONVEYANCE_FIELDS)
            writer.writeheader(); writer.writerows(rows)
        return path

    def test_dates_do_not_guess_centuries_days_or_timezones(self):
        cutoff = date(2026,12,28)
        for raw, state in [('', 'missing'),(None,'missing'),('2612','invalid'),('2026-02-30','invalid'),
                           ('2026-12-28 01:00:00','invalid'),('2026-12-28T00:00:00Z','invalid'),
                           ('2026-12-28','accepted'),('2026-12-29 00:00:00','future')]:
            with self.subTest(raw=raw): self.assertEqual(conveyance_date(raw,cutoff)[1],state)

    def test_all_rows_partition_and_unsupported_codes_are_preserved(self):
        path = self.write([transfer(),transfer(2,'0012345679','', ''),transfer(3,'0012345680','bad'),
                           transfer(4,'0012345681','2026-12-30 00:00:00','TO'),
                           transfer(5,'0012345682','2026-11-02','<unknown>')])
        profile = profile_conveyances(path,date(2026,12,28))
        self.assertEqual(profile['date_counts'],{'accepted':2,'missing':1,'invalid':1,'future':1})
        self.assertEqual(sum(profile['date_counts'].values()),profile['row_count'])
        self.assertEqual(profile['accepted_month_counts'],{'2026-11':1,'2026-12':1})
        self.assertEqual(profile['type_counts']['TO'],1)
        self.assertEqual(profile['future_dated_rows'][0]['source_calendar_date'],'2026-12-30')
        self.assertIn('year/month precision',profile['date_note'])
        self.assertIn('No sale price',profile['limits'])

    def test_watch_excludes_future_invalid_missing_and_orders_only_by_month(self):
        path = self.write([transfer(1,'0012345679','2026-12-20'),transfer(2,'0012345678','2026-12-01'),
                           transfer(3,'0012345680','2026-11-03'),transfer(4,'0012345681','2026-12-30')])
        rows, count = watch_rows(path,date(2026,12,28),limit=2)
        self.assertEqual(count,3)
        self.assertEqual([row['taxkey'] for row in rows],['0012345678','0012345679'])
        self.assertEqual(watch_rows(path,date(2026,12,28),'  exAMPle  ')[1],3)
        self.assertEqual(watch_rows(path,date(2026,12,28),'0012345680')[1],1)
        self.assertEqual(watch_rows(path,date(2026,12,28),'no match'),([],0))
        self.assertEqual(watch_rows(path,date(2026,12,30))[1],4)
        for query, limit in [(123,20),('a'*101,20),('',True),('',101)]:
            with self.assertRaises(ValueError):watch_rows(path,date(2026,12,28),query,limit)

    def test_immutable_acquisition_keeps_old_property_contract_and_rejects_bad_profile(self):
        api = TransferAPI()
        path, meta = download('conveyances',self.root,fetch=api,page_size=2)
        self.assertEqual(meta['conveyance_profile']['row_count'],1)
        self.assertFalse(any('OWNER' in field or 'FEE' in field for field in meta['fields']))
        meta['conveyance_profile']['latest_accepted_month'] = 'invented'
        (path.parent/'metadata.json').write_text(json.dumps(meta),encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'coverage'):load_snapshot('conveyances',self.root)

    def test_duplicate_parcels_fail_before_publishing_and_differences_ignore_api_ids(self):
        api = TransferAPI()
        _, before = download('conveyances',self.root,fetch=api,page_size=2)
        api.rows = [transfer(10,when='2026-11-01')]
        _, after = download('conveyances',self.root,True,api,page_size=2)
        change = compare_snapshots('conveyances',before['snapshot_id'],after['snapshot_id'],self.root)
        self.assertEqual(change['identity_field'],'TAXKEY')
        self.assertEqual(change['changed'][0]['fields'],['CONVEY_DATE'])
        self.assertIn('corrections',change['interpretation'])
        pointer = (self.root/'conveyances/latest.json').read_bytes()
        api.rows.append(transfer(11))
        with self.assertRaisesRegex(ValueError,'distinct'):download('conveyances',self.root,True,api,page_size=2)
        self.assertEqual((self.root/'conveyances/latest.json').read_bytes(),pointer)


if __name__ == '__main__':unittest.main()
