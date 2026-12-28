"""Keep historical rate denominators, product definitions and low-count states explicit."""

import csv
import json
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from local_mortgage_rates import (PRODUCT_FILTERS, RATE_COLUMNS, build_local_rates, load_local_rates,
                                 reported_rate, summarize_local_rates)
from test_hmda import eligible_row


def rate_row(rate='6', tract='55079000100', **changes):
    row = eligible_row() | {field:value for _,field,value in PRODUCT_FILTERS}
    return row | {'interest_rate':rate,'census_tract':tract} | changes


def write_rows(path, rows):
    fields = sorted(set(RATE_COLUMNS).union(*(set(row) for row in rows)))
    with path.open('w',encoding='utf-8',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=fields);writer.writeheader();writer.writerows(rows)


class LocalMortgageRateTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory();self.addCleanup(self.directory.cleanup)
        self.root=Path(self.directory.name);self.source=self.root/'hmda.csv'

    def test_county_tract_and_unlocated_records_reconcile_without_weighting(self):
        write_rows(self.source,[rate_row('6',loan_amount='100'),rate_row('8',loan_amount='999999'),
                                rate_row('10','55079000200'),rate_row('4','NA')])
        result=summarize_local_rates(self.source,minimum=2)
        self.assertEqual(result['county']['n_product_records'],4)
        self.assertEqual(result['county']['mean_percent'],'7.000')
        self.assertEqual(result['county']['median_percent'],'7.000')
        self.assertEqual(result['tracts'][0]['mean_percent'],'7.000')
        self.assertEqual(result['tracts'][1]['display_status'],'low_count')
        self.assertIsNone(result['tracts'][1]['mean_percent'])
        self.assertEqual(result['unlocated']['n_reported_rates'],1)
        self.assertIsNone(result['unlocated']['median_percent'])
        self.assertEqual(sum(row['n_reported_rates'] for row in result['tracts'])+result['unlocated']['n_reported_rates'],4)

    def test_product_and_outcome_exclusions_do_not_enter_rate_averages(self):
        rows=[rate_row('6'),rate_row('99',action_taken='3'),rate_row('99',action_taken='2'),
              rate_row('99',loan_type='2'),rate_row('99',conforming_loan_limit='NC'),
              rate_row('99',loan_term='180'),rate_row('99',intro_rate_period='60'),
              rate_row('99',negative_amortization='1111'),rate_row('99',total_units='2'),
              rate_row('99',occupancy_type='2')]
        write_rows(self.source,rows);result=summarize_local_rates(self.source,minimum=1)
        self.assertEqual(result['county']['mean_percent'],'6.000')
        self.assertEqual(result['first_exclusions']['originated'],2)
        self.assertEqual(result['excluded_product_values']['not_negative_amortization'],{'1111':1})
        self.assertEqual(sum(result['first_exclusions'].values())+result['county']['n_product_records'],len(rows))

    def test_zero_missing_exempt_na_and_invalid_values_remain_distinct(self):
        self.assertEqual(reported_rate('0'),('reported',Decimal(0)))
        for raw in ('NaN','Infinity','-1','101','not numeric'):
            self.assertEqual(reported_rate(raw),('invalid_or_out_of_range',None))
        write_rows(self.source,[rate_row(value) for value in ('0','','NA','Exempt','bad')])
        result=summarize_local_rates(self.source,minimum=1)['county']
        self.assertEqual(result['rate_states'],{'reported':1,'missing':1,'not_applicable':1,'exempt':1,'invalid_or_out_of_range':1})
        self.assertEqual(result['mean_percent'],'0.000')
        write_rows(self.source,[rate_row('NA')])
        self.assertEqual(summarize_local_rates(self.source)['county']['display_status'],'no_reported_rates')

    def test_display_threshold_is_inclusive_and_never_a_boolean(self):
        write_rows(self.source,[rate_row('6'),rate_row('8')])
        self.assertEqual(summarize_local_rates(self.source,2)['county']['median_percent'],'7.000')
        self.assertIsNone(summarize_local_rates(self.source,3)['county']['median_percent'])
        for minimum in (0,-1,True,1.5):
            with self.assertRaises(ValueError):summarize_local_rates(self.source,minimum)

    def test_versions_are_immutable_and_stale_input_requires_rebuilding(self):
        write_rows(self.source,[rate_row('6')]);root=self.root/'summaries'
        first=build_local_rates(self.source,root,1)
        self.assertEqual(load_local_rates(self.source,root),first)
        second=build_local_rates(self.source,root,1)
        self.assertNotEqual(first['snapshot_id'],second['snapshot_id'])
        self.assertTrue((root/first['snapshot_id']/'summary.json').is_file())
        write_rows(self.source,[rate_row('7')])
        with self.assertRaisesRegex(ValueError,'input changed'):load_local_rates(self.source,root)

    def test_failed_reads_and_changed_source_leave_the_prior_pointer_intact(self):
        write_rows(self.source,[rate_row('6')]);root=self.root/'summaries';build_local_rates(self.source,root,1)
        pointer=(root/'latest.json').read_bytes()
        with patch('local_mortgage_rates.file_sha256',side_effect=['before','after']):
            with self.assertRaisesRegex(ValueError,'changed during'):build_local_rates(self.source,root,1)
        self.assertEqual((root/'latest.json').read_bytes(),pointer)
        self.source.write_text('action_taken,action_taken\n1,1\n')
        with self.assertRaises(ValueError):build_local_rates(self.source,root,1)
        self.assertEqual((root/'latest.json').read_bytes(),pointer)

    def test_corrupt_saved_bytes_and_pointer_traversal_are_rejected(self):
        write_rows(self.source,[rate_row('6')]);root=self.root/'summaries';result=build_local_rates(self.source,root,1)
        path=root/result['snapshot_id']/'summary.json';path.write_bytes(path.read_bytes()+b'corrupt')
        with self.assertRaises(ValueError):load_local_rates(self.source,root)
        (root/'latest.json').write_text(json.dumps({'snapshot_id':'../outside'}))
        with self.assertRaises(ValueError):load_local_rates(self.source,root)

    def test_summary_does_not_export_application_level_fields(self):
        write_rows(self.source,[rate_row('6',lei='individual-source-value-not-for-output')])
        result=summarize_local_rates(self.source,minimum=1)
        self.assertNotIn('individual-source-value-not-for-output',json.dumps(result))
        self.assertNotIn('lei',result)


if __name__ == '__main__':unittest.main()
