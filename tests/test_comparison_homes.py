"""Independently check cohort rules, historical timing, deduplication, and price-independent ordering."""

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from comparison_homes import DEFAULT_RULES, build_comparisons, default_rules, load_rules
from datetime import date
from sales_periods import sales_definition
from comparison_view import render_comparisons
from property_lookup import number_label
from property_sources import PROPERTY_FIELDS, SALES_FIELDS
from test_property_lookup import property_row, sale_row, write_csv


SUBJECT = "0012345678"


def home(key=SUBJECT, **changes):
    row = property_row(key)
    row.update({"C_A_CLASS":"1", "YR_ASSMT":"2026", "BLDG_AREA":"1000", "LOT_AREA":"5000",
                "YR_BUILT":"1950", "NR_UNITS":"1", "BEDROOMS":"3", "BATHS":"1", "POWDER_ROOMS":"0"})
    row.update(changes)
    return row


def sale(key="0012345679", row_id="1", **changes):
    row = sale_row(row_id)
    row.update({"taxkey":key, "PropType":"Residential", "Units":"1", "SoldAsVacantLand":"N", "FinishedSqft":"900"})
    row.update(changes)
    return row


class ComparisonHomeTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.properties = self.root / "properties.csv"
        self.sales = self.root / "sales.csv"

    def build(self, homes, sales, rules=DEFAULT_RULES):
        write_csv(self.properties, PROPERTY_FIELDS, homes)
        write_csv(self.sales, SALES_FIELDS, sales)
        return build_comparisons(self.properties, self.sales, SUBJECT, rules)

    def test_inclusive_windows_and_signed_differences(self):
        candidate = home("0012345679", BLDG_AREA="1250", LOT_AREA="7500", YR_BUILT="1970", BEDROOMS="4", POWDER_ROOMS="1")
        result = self.build([home(),candidate],[sale()])
        self.assertEqual(result["status"], "matches")
        self.assertEqual(result["candidate_pool"][0]["differences"]["building_area_relative"], .25)
        self.assertEqual(result["candidate_pool"][0]["differences"]["year_built"], 20)
        self.assertEqual(sum(result["row_outcomes"].values()), 1)
        for field, value, outcome in (("BLDG_AREA","1251","building_area_window"),("LOT_AREA","7501","lot_area_window"),
                                      ("YR_BUILT","1971","year_built_window"),("BEDROOMS","5","bedroom_window"),
                                      ("BATHS","2","full_bath_window"),("POWDER_ROOMS","2","half_bath_window")):
            changed = dict(candidate); changed[field] = value
            with self.subTest(field=field):
                result = self.build([home(),changed],[sale()])
                self.assertEqual(result["row_outcomes"][outcome], 1)
                self.assertEqual(result["status"], "no_matches")

    def test_subject_is_excluded_and_unsupported_or_missing_subjects_do_not_fall_back(self):
        result = self.build([home()],[sale(SUBJECT)])
        self.assertEqual(result["row_outcomes"]["subject_parcel"], 1)
        for changes,status in (({"C_A_CLASS":"5"},"subject_unsupported"),({"NR_UNITS":"2"},"subject_unsupported"),
                                ({"BLDG_AREA":"0"},"subject_incomplete"),({"BEDROOMS":""},"subject_incomplete")):
            with self.subTest(changes=changes):
                result = self.build([home(**changes)],[sale()])
                self.assertEqual(result["status"], status)
                self.assertEqual(result["row_outcomes"]["not_evaluated"], 1)
                self.assertEqual(result["candidate_pool"], [])

    def test_sale_eligibility_reasons_reconcile(self):
        cases = [({"PropType":"Condominium"},"sale_property_type"),({"SoldAsVacantLand":"Y"},"vacant_or_unknown"),
                 ({"Units":"2"},"sale_unit_count"),({"Sale_date":"01/01/2023"},"sale_date_or_year"),
                 ({"Sale_date":"unknown"},"sale_date_or_year"),({"Sale_price":"NaN"},"sale_price"),
                 ({"Sale_price":"0"},"sale_price"),({"taxkey":"9999999999"},"unmatched_parcel")]
        for changes,outcome in cases:
            with self.subTest(changes=changes):
                result = self.build([home(),home("0012345679")],[sale(**changes)])
                self.assertEqual(result["row_outcomes"][outcome], 1)
                self.assertEqual(sum(result["row_outcomes"].values()), result["source_sale_rows"])

    def test_current_parcel_ambiguity_missing_fields_and_year_are_not_silently_accepted(self):
        for changes,outcome in (({"C_A_CLASS":"2"},"current_property_type"),({"NR_UNITS":"2"},"current_unit_count"),
                                ({"LOT_AREA":"0"},"incomplete_physical_fields"),({"YR_ASSMT":"2025"},"assessment_year_mismatch"),
                                ({"YR_BUILT":"2025"},"construction_after_sale")):
            with self.subTest(changes=changes):
                result = self.build([home(YR_BUILT="2020"),home("0012345679",**changes)],[sale()])
                self.assertEqual(result["row_outcomes"][outcome], 1)
        result = self.build([home(),home("0012345679"),home("0012345679")],[sale()])
        self.assertEqual(result["row_outcomes"]["ambiguous_parcel"], 1)

    def test_latest_eligible_sale_and_same_day_id_tie_are_price_independent(self):
        rows = [sale(row_id="1",Sale_date="01/01/2024",Sale_price="900000"),
                sale(row_id="2",Sale_date="06/01/2024",Sale_price="300000"),
                sale(row_id="3",Sale_date="06/01/2024",Sale_price="100000"),
                sale(row_id="4",Sale_date="12/01/2024",SoldAsVacantLand="Y")]
        result = self.build([home(),home("0012345679")],rows)
        candidate = result["candidate_pool"][0]
        self.assertEqual(candidate["sale"]["_id"], "3")
        self.assertEqual(len(candidate["eligible_sales"]), 3)
        self.assertEqual(result["eligible_sale_rows"], 3)
        self.assertEqual(result["eligible_parcels"], 1)
        for row in rows: row["Sale_price"] = "9999999"
        second = self.build([home(),home("0012345679")],list(reversed(rows)))
        self.assertEqual(second["candidate_pool"][0]["sale"]["_id"], "3")

    def test_ranking_ignores_price_assessment_and_input_order(self):
        homes = [home(),home("0012345680",BLDG_AREA="1100"),home("0012345679",BLDG_AREA="1010")]
        rows = [sale("0012345680","1",Sale_price="900000"),sale("0012345679","2",Sale_price="50000")]
        first = self.build(homes,rows)
        order = [candidate["taxkey"] for candidate in first["candidate_pool"]]
        self.assertEqual(order,["0012345679","0012345680"])
        for row in rows: row["Sale_price"] = "1234567"
        for row in homes: row["C_A_TOTAL"] = "999999999"
        second = self.build(list(reversed(homes)),list(reversed(rows)))
        self.assertEqual([candidate["taxkey"] for candidate in second["candidate_pool"]],order)

    def test_sale_finished_area_is_not_substituted_for_current_building_area(self):
        result = self.build([home(),home("0012345679")],[sale(FinishedSqft="99999")])
        self.assertEqual(result["candidate_pool"][0]["features"]["building_area_sqft"],1000)
        self.assertEqual(result["candidate_pool"][0]["sale"]["FinishedSqft"],"99999")
        self.assertEqual(result["candidate_pool"][0]["differences"]["building_area_sqft"],0)

    def test_display_limit_keeps_full_pool_and_rules_are_exported(self):
        rules = load_rules(); rules["display_limit"] = 1
        path = self.root / "rules.json"; path.write_text(json.dumps(rules))
        result = self.build([home(),home("0012345679"),home("0012345680")],
                            [sale(),sale("0012345680","2")],path)
        self.assertEqual(result["displayed_count"],1)
        self.assertEqual(result["eligible_parcels"],2)
        self.assertEqual([c["displayed"] for c in result["candidate_pool"]],[True,False])
        self.assertEqual(result["rules"]["display_limit"],1)
        self.assertIn("rules_sha256",result["inputs"])

    def test_duplicate_sale_ids_and_unsupported_rule_changes_are_rejected(self):
        with self.assertRaises(ValueError):
            self.build([home(),home("0012345679")],[sale(),sale()])
        rules = load_rules(); rules["building_area_tolerance"] = float('nan')
        path = self.root / "rules.json"; path.write_text(json.dumps(rules))
        with self.assertRaises(ValueError): load_rules(path)
        rules = load_rules(); rules["assessment_class"] = "5"; path.write_text(json.dumps(rules))
        with self.assertRaises(ValueError): load_rules(path)

    def test_each_new_period_uses_its_raw_schema_and_explicit_rules(self):
        for year in (2025,2026):
            with self.subTest(year=year):
                write_csv(self.properties,PROPERTY_FIELDS,[home(),home("0012345679")])
                row=sale(Sale_date=f"01/02/{year}")
                row['SoldasVacantFlag']='0';row.pop('SoldAsVacantLand')
                write_csv(self.sales,sales_definition(year)['fields'],[row])
                result=build_comparisons(self.properties,self.sales,SUBJECT,sales_year=year,as_of=date(2026,12,23))
                self.assertEqual(result['eligible_parcels'],1)
                self.assertEqual(result['rules']['sales_year'],year)
                self.assertEqual(result['candidate_pool'][0]['sale']['SoldasVacantFlag'],'0')
                self.assertNotIn('SoldAsVacantLand',result['candidate_pool'][0]['sale'])
                markup=render_comparisons(result,number_label)
                self.assertIn(f'latest eligible {year} sale',markup)
                self.assertNotIn('2024',markup)
                with self.assertRaisesRegex(ValueError,'selected sales year'):
                    build_comparisons(self.properties,self.sales,SUBJECT,DEFAULT_RULES,sales_year=year)
                self.assertEqual(load_rules(default_rules(year))['sales_year'],year)

    def test_new_period_rejects_unknown_vacancy_future_and_wrong_year_events(self):
        write_csv(self.properties,PROPERTY_FIELDS,[home(),home("0012345679")])
        cases=[('0','12/30/2026','future_sale_date'),('0','01/01/2025','sale_date_or_year'),
               ('1','01/02/2026','vacant_or_unknown'),('NULL','01/02/2026','vacant_or_unknown')]
        for flag,sold,outcome in cases:
            row=sale(Sale_date=sold);row.pop('SoldAsVacantLand');row['SoldasVacantFlag']=flag
            write_csv(self.sales,sales_definition(2026)['fields'],[row])
            result=build_comparisons(self.properties,self.sales,SUBJECT,sales_year=2026,as_of=date(2026,12,23))
            self.assertEqual(result['row_outcomes'][outcome],1)
            self.assertEqual(result['eligible_parcels'],0)

    def test_new_period_does_not_silently_read_legacy_schema(self):
        write_csv(self.properties,PROPERTY_FIELDS,[home(),home("0012345679")])
        write_csv(self.sales,SALES_FIELDS,[sale()])
        with self.assertRaises(ValueError):
            build_comparisons(self.properties,self.sales,SUBJECT,sales_year=2026)


if __name__ == "__main__":
    unittest.main()
