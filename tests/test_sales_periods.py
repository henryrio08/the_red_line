"""Protect annual identity, source flags, observed dates, and failed refresh behavior."""

import csv
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))

from download_properties import download, load_snapshot
from property_sources import SOURCES
from sales_periods import profile_sales, sales_definition, vacant_status


def sales_row(year=2026, row_id=1, flag='0', sold=None):
    fields=SOURCES[f'sales_{year}']['fields']
    row=dict.fromkeys(fields,'')
    row.update({'_id':row_id,'taxkey':'0012345678','Sale_date':sold or f'01/02/{year}',
                'Sale_price':'200000','Units':'1','PropType':'Residential'})
    row[SOURCES[f'sales_{year}']['vacant_field']]=flag
    return row


def write_sales(path,year,rows):
    with path.open('w',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=SOURCES[f'sales_{year}']['fields'])
        writer.writeheader();writer.writerows(rows)


class SalesAPI:
    def __init__(self,year=2026):
        self.year=year
        self.rows=[sales_row(year)]

    def __call__(self,action,parameters):
        definition=sales_definition(self.year)
        if action=='package_show':
            return {'title':'Invented annual sales','license_id':'cc-by','metadata_modified':'2026-12-01',
                    'resources':[{'id':definition['resource_id'],'name':str(self.year),'datastore_active':True,
                                  'datastore_contains_all_records_of_source_file':True,'last_modified':'2026-12-01'}]}
        offset,limit=parameters['offset'],parameters['limit']
        return {'total':len(self.rows),'total_was_estimated':False,'records':self.rows[offset:offset+limit],
                'fields':[{'id':field,'type':'int' if field=='_id' else 'text'} for field in definition['fields']]}


class SalesPeriodTests(unittest.TestCase):
    def test_flag_adapter_retains_unknowns_and_uses_the_selected_schema(self):
        self.assertEqual(vacant_status({'SoldAsVacantLand':'N'},2024),'N')
        self.assertEqual(vacant_status({'SoldasVacantFlag':'0'},2026),'N')
        self.assertEqual(vacant_status({'SoldasVacantFlag':'1'},2025),'Y')
        for raw in ('','NULL','2',None):
            self.assertIsNone(vacant_status({'SoldasVacantFlag':raw},2026))
        self.assertIsNone(vacant_status({'SoldAsVacantLand':'N'},2026))
        with self.assertRaises(ValueError): sales_definition(2027)

    def test_profile_records_observed_range_empty_months_and_literal_nulls(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'sales.csv'
            rows=[sales_row(sold='01/02/2026'),sales_row(row_id=2,sold='10/15/2026',flag='1')]
            rows[1]['FinishedSqft']='NULL'
            write_sales(path,2026,rows)
            before=path.read_bytes()
            result=profile_sales(path,2026,date(2026,12,23))
            self.assertEqual(result['latest_sale_date'],'2026-10-15')
            self.assertEqual(result['monthly_counts']['2026-11'],0)
            self.assertEqual(result['literal_missing_counts']['FinishedSqft'],1)
            self.assertEqual(result['interpreted_vacant_counts'],{'N':1,'Y':1,'unknown':0})
            self.assertEqual(result['calendar_status'],'current_year_published_file')
            self.assertEqual(path.read_bytes(),before)

    def test_wrong_year_and_invalid_dates_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'sales.csv'
            for sold in ('01/01/2025','unknown'):
                write_sales(path,2026,[sales_row(sold=sold)])
                with self.subTest(sold=sold),self.assertRaises(ValueError):
                    profile_sales(path,2026,date(2026,12,23))

    def test_future_rows_remain_in_source_audit_but_are_not_current_events(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'sales.csv'
            write_sales(path,2026,[sales_row(),sales_row(row_id=2,sold='12/30/2026')])
            result=profile_sales(path,2026,date(2026,12,23))
            self.assertEqual(result['latest_sale_date'],'2026-12-30')
            self.assertEqual(result['latest_nonfuture_sale_date'],'2026-01-02')
            self.assertEqual(result['future_dated_rows'],[{'api_row_id':'2','taxkey':'0012345678','sale_date':'2026-12-30'}])
            self.assertEqual(result['observed_sale_rows'],2)

    def test_sales_snapshot_profiles_are_verified_and_bad_refresh_preserves_previous(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);api=SalesAPI()
            path,metadata=download('sales_2026',root,fetch=api,page_size=2)
            self.assertEqual(metadata['sales_period_profile']['reporting_year'],2026)
            self.assertIn('SoldasVacantFlag',path.read_text().splitlines()[0])
            api.rows[0]['Sale_date']='01/01/2025'
            with self.assertRaises(ValueError): download('sales_2026',root,True,api,page_size=2)
            self.assertEqual(load_snapshot('sales_2026',root)[0],path)


if __name__=='__main__': unittest.main()
