"""Check geographic joins, missing boundaries, thresholds, and provenance."""

import csv
import json
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from download_boundaries import LAYER_URL
from hmda import COHORT_ID, decision_summary, file_sha256, write_json
from join_boundaries import JOINED_NAME, join
from summarize_tracts import SUMMARY_COLUMNS
from test_boundaries import collection, feature


class JoinTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.csv = self.root/'summary.csv'
        self.meta = self.root/'summary.json'
        self.boundaries = self.root/'boundaries.geojson'
        self.provenance = self.root/'boundaries.metadata.json'
        self.output = self.root/'output'
        self.rows = []
        for geoid, counts, status in [
            ('55079000100', Counter({'1':1,'2':1,'3':1}), 'enough_data'),
            ('55079000200', Counter({'3':1}), 'low_count'),
        ]:
            summary = decision_summary(counts)
            self.rows.append({'geoid':geoid,'year':'2024','cohort_id':COHORT_ID,**summary,
                              'display_status':status,'display_denial_rate':summary['denial_rate'] if status=='enough_data' else None})
        self.write_summary()
        self.metadata = {'format_version':1, 'cohort_id':COHORT_ID, 'year':'2024','county_code':'55079',
                         'minimum_display_decisions':3, 'summary_csv_sha256':file_sha256(self.csv),
                         'observed_tract_count':2, 'located_summary':decision_summary(Counter({'1':1,'2':1,'3':2})),
                         'unlocated_summary':decision_summary(Counter({'3':1})),
                         'county_summary':decision_summary(Counter({'1':1,'2':1,'3':3}))}
        write_json(self.meta,self.metadata)
        self.write_boundaries(['55079000100','55079000200','55079000300'])

    def write_summary(self):
        with self.csv.open('w',newline='') as file:
            writer=csv.DictWriter(file,fieldnames=SUMMARY_COLUMNS)
            writer.writeheader()
            writer.writerows(self.rows)

    def write_boundaries(self, geoids):
        write_json(self.boundaries, collection(*(feature(geoid) for geoid in geoids)))
        write_json(self.provenance,{'vintage':'2020','county_code':'55079','crs':'EPSG:4326',
                                  'layer_url':LAYER_URL,'sha256':file_sha256(self.boundaries),'feature_count':len(geoids)})

    def run_join(self):
        return join(self.csv,self.meta,self.boundaries,self.provenance,self.output)

    def test_left_join_distinguishes_low_counts_and_no_decisions(self):
        audit=self.run_join()
        self.assertEqual(audit['matched_summary_count'],2)
        self.assertEqual(audit['display_status_counts'],{'enough_data':1,'low_count':1,'no_eligible_decisions':1})
        data=json.loads((self.output/JOINED_NAME).read_text())
        properties=[f['properties'] for f in data['features']]
        self.assertIsNone(properties[1]['display_denial_rate'])
        self.assertIsNone(properties[2]['denial_rate'])
        self.assertEqual(properties[2]['n_decisions'],0)
        self.assertEqual(audit['mapped_summary']['n_decisions'],4)
        self.assertEqual(audit['county_summary']['n_decisions'],5)

    def test_unmatched_ids_stay_in_the_audit(self):
        self.write_boundaries(['55079000100','55079000300'])
        audit=self.run_join()
        self.assertEqual(audit['unmatched_summary_geoids'],['55079000200'])
        self.assertEqual(audit['unmatched_summary']['n_decisions'],1)
        self.assertEqual(audit['mapped_summary']['n_decisions'],3)

    def test_modified_summary_is_rejected(self):
        self.csv.write_text(self.csv.read_text()+'\n')
        with self.assertRaisesRegex(ValueError,'does not match'):
            self.run_join()

    def test_duplicate_rows_and_incorrect_threshold_status_are_rejected(self):
        for rows in [self.rows+[self.rows[0]], [self.rows[0],self.rows[1]|{'display_status':'enough_data'}]]:
            self.rows=rows
            self.write_summary()
            self.metadata['summary_csv_sha256']=file_sha256(self.csv)
            write_json(self.meta,self.metadata)
            with self.assertRaises(ValueError):
                self.run_join()

    def test_wrong_vintage_is_rejected(self):
        meta=json.loads(self.provenance.read_text())
        write_json(self.provenance,meta|{'vintage':'2010'})
        with self.assertRaisesRegex(ValueError,'vintage'):
            self.run_join()


if __name__=='__main__':
    unittest.main()
